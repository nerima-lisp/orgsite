local config = pandoc.json.decode(os.getenv('MD2ORG_CONFIG'))
local first_h1 = true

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

return {
  {Header = Header},
  {Div = Div, Str = Str, Image = Image, Link = Link, Code = Code}
}
