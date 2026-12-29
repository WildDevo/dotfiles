-- Completion from LSP, snippets (friendly-snippets), buffer words and paths.
-- blink.cmp replaces nvim-cmp and its sources, LuaSnip and lspkind.
return {
  "saghen/blink.cmp",
  version = "1.*", -- release tags come with a prebuilt fuzzy matcher (no Rust needed)
  event = "InsertEnter",
  dependencies = { "rafamadriz/friendly-snippets" }, -- useful snippets
  ---@module 'blink.cmp'
  ---@type blink.cmp.Config
  opts = {
    -- default preset: <C-space> show/docs, <C-e> cancel, <C-y> accept,
    -- <C-n>/<C-p> select, <C-b>/<C-f> scroll docs, <Tab>/<S-Tab> snippet jumps
    keymap = {
      preset = "default",
      ["<C-k>"] = { "select_prev", "fallback" }, -- previous suggestion
      ["<C-j>"] = { "select_next", "fallback" }, -- next suggestion
      ["<CR>"] = { "accept", "fallback" }, -- accept only an item you selected
    },
    completion = {
      -- Nothing is selected until you pick something, so Enter still inserts a newline
      list = { selection = { preselect = false } },
      documentation = { auto_show = true },
      -- icon, name, then the kind (Function, Variable...) like lspkind showed
      menu = {
        draw = { columns = { { "kind_icon" }, { "label", "label_description", gap = 1 }, { "kind" } } },
      },
    },
    sources = { default = { "lsp", "snippets", "buffer", "path" } },
    cmdline = { enabled = false }, -- keep Neovim's own : completion
  },
}
