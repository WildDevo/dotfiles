-- Fuzzy finding with snacks.nvim's picker (it replaced Telescope). snacks is
-- set up in snacks.lua; lazy.nvim merges these keys into that spec.
-- In the picker: <C-j>/<C-k> move, <C-q> sends the results to the quickfix list.
return {
  "folke/snacks.nvim",
  keys = {
    { "<leader>ff", function() Snacks.picker.files({ hidden = true }) end, desc = "Find files (incl. hidden)" },
    {
      "<leader>fa",
      function() Snacks.picker.files({ hidden = true, ignored = true }) end,
      desc = "Find files (incl. hidden + gitignored)",
    },
    { "<leader>fr", function() Snacks.picker.recent() end, desc = "Recent files" },
    -- follow = rg -L, which the Telescope grep used too
    {
      "<leader>fs",
      function() Snacks.picker.grep({ hidden = true, follow = true }) end,
      desc = "Live grep (incl. hidden)",
    },
    {
      "<leader>fS",
      function() Snacks.picker.grep({ hidden = true, ignored = true, follow = true }) end,
      desc = "Live grep (incl. hidden + gitignored)",
    },
    { "<leader>fc", function() Snacks.picker.grep_word({ follow = true }) end, desc = "Grep word under cursor" },
  },
}
