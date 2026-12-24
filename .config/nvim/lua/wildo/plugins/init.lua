return {
  "nvim-lua/plenary.nvim", -- lua functions that many plugins use

  "christoomey/vim-tmux-navigator", -- tmux & split window navigation

  {
    -- Replace with register contents using a motion: gs + motion, gss = line.
    -- Not on the plugin's default gr: nvim's built-in LSP maps (grn, gra, gri,
    -- grt, grx) swallow griw, gra(, ... and its grr hid "references".
    "inkarkat/vim-ReplaceWithRegister",
    init = function()
      -- Mapping the <Plug>s before the plugin loads makes it skip gr/grr.
      vim.keymap.set("n", "gs", "<Plug>ReplaceWithRegisterOperator", { desc = "Replace with register" })
      vim.keymap.set("n", "gss", "<Plug>ReplaceWithRegisterLine", { desc = "Replace line with register" })
      vim.keymap.set("x", "gs", "<Plug>ReplaceWithRegisterVisual", { desc = "Replace selection with register" })
    end,
  },
}
