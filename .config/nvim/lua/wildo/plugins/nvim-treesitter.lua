-- nvim-treesitter `main`: it only installs parsers and queries; highlighting,
-- indentation and selection are switched on here with Neovim's own API.
-- Needs tree-sitter-cli (brew install tree-sitter-cli) and a C compiler.
local parsers = {
  "json",
  "javascript",
  "typescript",
  "tsx",
  "yaml",
  "html",
  "css",
  "prisma",
  "markdown",
  "markdown_inline",
  "svelte",
  "graphql",
  "bash",
  "lua",
  "vim",
  "dockerfile",
  "gitignore",
  "query",
  "erlang",
  "terraform",
  "go",
  "elixir",
}

return {
  {
    "nvim-treesitter/nvim-treesitter",
    branch = "main",
    lazy = false, -- main doesn't support lazy-loading
    build = ":TSUpdate",
    config = function()
      require("nvim-treesitter").install(parsers) -- no-op once installed

      vim.api.nvim_create_autocmd("FileType", {
        group = vim.api.nvim_create_augroup("wildo_treesitter", { clear = true }),
        callback = function(args)
          local lang = vim.treesitter.language.get_lang(vim.bo[args.buf].filetype)
          if not lang or not vim.treesitter.language.add(lang) then
            return -- no parser installed for this filetype
          end
          vim.treesitter.start(args.buf, lang)
          -- Only where the language has indent queries, as on master
          local ok, indents = pcall(vim.treesitter.query.get, lang, "indents")
          if ok and indents then
            vim.bo[args.buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
          end
        end,
      })

      -- Incremental selection (built into Neovim 0.12): <C-space> selects the
      -- node under the cursor, again to grow to its parent, <bs> to shrink.
      vim.keymap.set({ "n", "x" }, "<C-space>", function()
        vim.treesitter.select("parent", vim.v.count1)
      end, { desc = "Select treesitter node / grow selection" })
      vim.keymap.set("x", "<bs>", function()
        vim.treesitter.select("child", vim.v.count1)
      end, { desc = "Shrink treesitter selection" })

      -- enable nvim-ts-context-commentstring plugin for commenting tsx and jsx
      require("ts_context_commentstring").setup({})
    end,
  },
  {
    -- Auto-close and auto-rename HTML/JSX tags. master set this up through
    -- nvim-treesitter's `autotag` module; on main it needs its own setup().
    "windwp/nvim-ts-autotag",
    event = { "BufReadPre", "BufNewFile" },
    opts = {},
  },
}
