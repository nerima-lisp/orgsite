local config = pandoc.json.decode(os.getenv('MD2ORG_CONFIG'))
local first_h1 = true

function Header(el)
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

function Link(el)
  local target = config.links[el.target]
  if target then
    el.target = target
    return el
  end
end
