local config = pandoc.json.decode(os.getenv('MD2ORG_CONFIG'))
local first_h1 = true

local function is_cjk(character)
  if not character or character == '' then
    return false
  end
  local code = utf8.codepoint(character)
  if code == 0x3000 then
    return false
  end
  return (code >= 0x2E80 and code <= 0x9FFF)
      or (code >= 0xF900 and code <= 0xFAFF)
      or (code >= 0xFE30 and code <= 0xFE4F)
      or (code >= 0xFF00 and code <= 0xFFEF)
      or (code >= 0x20000 and code <= 0x2FA1F)
end

local function edge_character(inline, last)
  if inline == nil or (inline.t ~= 'Str' and inline.t ~= 'RawInline') then
    return nil
  end
  local text = inline.text
  if text == '' then
    return nil
  end
  if last then
    return text:sub(utf8.offset(text, -1))
  end
  return text:sub(1, utf8.offset(text, 2) - 1)
end

-- The marked pass records which code spans actually received a space, so
-- md2org only drops a warning for an insertion it can observe.
local function marker(inline, side)
  if inline.t ~= 'Code' or not config.space_marker then
    return nil
  end
  local hex = inline.text:gsub('.', function(character)
    return string.format('%02x', string.byte(character))
  end)
  return pandoc.RawInline('org', 'MD2ORGSPACED' .. config.space_marker .. side .. ':' .. hex .. 'END')
end

-- Org only recognizes =verbatim=, ~code~, *bold*, and /italic/ when the
-- delimiter is preceded and followed by the characters allowed by
-- org-emphasis-regexp-components.  Japanese text puts CJK characters next to
-- the delimiters, so insert a space outside the markup to keep it visible.
local function space_cjk(inlines)
  local result = pandoc.List()
  for index, inline in ipairs(inlines) do
    if inline.t == 'Code' or inline.t == 'Strong' or inline.t == 'Emph' then
      if is_cjk(edge_character(inlines[index - 1], true)) then
        local mark = marker(inline, 'L')
        if mark then
          result:insert(mark)
        end
        result:insert(pandoc.Space())
      end
      result:insert(inline)
      if is_cjk(edge_character(inlines[index + 1], false)) then
        result:insert(pandoc.Space())
        local mark = marker(inline, 'R')
        if mark then
          result:insert(mark)
        end
      end
    else
      result:insert(inline)
    end
  end
  return result
end

function Inlines(el)
  return space_cjk(el)
end

function Header(el)
  if config.render_headings then
    el.level = 1
    el.identifier = ""
    return el
  end
  if el.level == 1 and first_h1 then
    first_h1 = false
    return pandoc.RawBlock('org', '#+TITLE: ' .. pandoc.utils.stringify(el.content))
  end
  if el.level > 1 then
    el.level = el.level - 1
  end
  if not config.explicit_ids[el.identifier] then
    el.identifier = ''
  end
  return el
end

function Div(el)
  if not el.classes:includes('md2org-admonition') then
    return nil
  end
  local kind = el.attributes.kind
  local title = el.attributes.title or ''
  if el.attributes.titlehex then
    title = el.attributes.titlehex:gsub('%x%x', function(byte) return string.char(tonumber(byte, 16)) end)
  end
  local blocks = {pandoc.RawBlock('org', '#+begin_' .. kind .. (title ~= '' and ' ' .. title or ''))}
  blocks = pandoc.List(blocks)
  blocks:extend(el.content)
  blocks:insert(pandoc.RawBlock('org', '#+end_' .. kind))
  return blocks
end

function Str(el)
  local text = el.text
  local parts = pandoc.List()
  while #text > 0 do
    local position, character
    for _, symbol in ipairs({"—", "–", "…", "‘", "’", "“", "”"}) do
      local found = text:find(symbol, 1, true)
      if found and (not position or found < position) then
        position, character = found, symbol
      end
    end
    if not position then
      parts:insert(pandoc.Str(text))
      break
    end
    if position > 1 then parts:insert(pandoc.Str(text:sub(1, position - 1))) end
    parts:insert(pandoc.RawInline("org", character))
    text = text:sub(position + #character)
  end
  return parts
end

function Code(el)
  if el.text:find("=", 1, true) and not el.text:find("~", 1, true) then
    return pandoc.RawInline("org", "~" .. el.text .. "~")
  end
end

function Image(el)
  local alt = pandoc.utils.stringify(el.caption)
  local title = el.title or ""
  if title:sub(1, 4) == "fig:" then title = title:sub(5) end
  local description = alt
  if title ~= "" then
    description = description ~= "" and (description .. " — " .. title) or title
  end
  if description == "" then return nil end
  return {el, pandoc.Space(), pandoc.Str("(" .. description .. ")")}
end

function Link(el)
  local target = config.links[el.target]
  if target then
    if target:sub(1, 1) == "*" or target:sub(1, 1) == "#" then
      local label = pandoc.write(pandoc.Pandoc({pandoc.Plain(el.content)}), "org"):gsub("%s+$", "")
      return pandoc.RawInline("org", "[[" .. target .. "][" .. label .. "]]")
    end
    el.target = target
    return el
  end
end

-- Header and Image stringify their content, so process them before the inline
-- pass inserts spaces that would otherwise leak into plain text.
return {
  {Header = Header},
  {Image = Image},
  {Inlines = Inlines},
  {Div = Div, Str = Str, Link = Link, Code = Code}
}
