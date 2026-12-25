-- Treesitter text objects: select, swap and move by function, class, parameter...
-- `main` branch, to match nvim-treesitter's (see nvim-treesitter.lua).

-- { query, desc } for operator-pending and visual mode
local selects = {
  ["a="] = { "@assignment.outer", "Select outer part of an assignment" },
  ["i="] = { "@assignment.inner", "Select inner part of an assignment" },
  ["l="] = { "@assignment.lhs", "Select left hand side of an assignment" },
  ["r="] = { "@assignment.rhs", "Select right hand side of an assignment" },

  -- works for javascript/typescript files (custom capture I created in after/queries/ecma/textobjects.scm)
  ["a:"] = { "@property.outer", "Select outer part of an object property" },
  ["i:"] = { "@property.inner", "Select inner part of an object property" },
  ["l:"] = { "@property.lhs", "Select left part of an object property" },
  ["r:"] = { "@property.rhs", "Select right part of an object property" },

  ["aa"] = { "@parameter.outer", "Select outer part of a parameter/argument" },
  ["ia"] = { "@parameter.inner", "Select inner part of a parameter/argument" },

  ["ai"] = { "@conditional.outer", "Select outer part of a conditional" },
  ["ii"] = { "@conditional.inner", "Select inner part of a conditional" },

  ["al"] = { "@loop.outer", "Select outer part of a loop" },
  ["il"] = { "@loop.inner", "Select inner part of a loop" },

  ["af"] = { "@call.outer", "Select outer part of a function call" },
  ["if"] = { "@call.inner", "Select inner part of a function call" },

  ["am"] = { "@function.outer", "Select outer part of a method/function definition" },
  ["im"] = { "@function.inner", "Select inner part of a method/function definition" },

  ["ac"] = { "@class.outer", "Select outer part of a class" },
  ["ic"] = { "@class.inner", "Select inner part of a class" },
}

-- { function, query, desc } in normal mode
local swaps = {
  ["<leader>na"] = { "swap_next", "@parameter.inner", "Swap parameter/argument with next" },
  ["<leader>n:"] = { "swap_next", "@property.outer", "Swap object property with next" },
  ["<leader>nm"] = { "swap_next", "@function.outer", "Swap function with next" },
  ["<leader>pa"] = { "swap_previous", "@parameter.inner", "Swap parameter/argument with prev" },
  ["<leader>p:"] = { "swap_previous", "@property.outer", "Swap object property with prev" },
  ["<leader>pm"] = { "swap_previous", "@function.outer", "Swap function with previous" },
}

-- { function, query, query group, desc } in normal, visual and operator-pending mode
local moves = {
  ["]f"] = { "goto_next_start", "@call.outer", "textobjects", "Next function call start" },
  ["]m"] = { "goto_next_start", "@function.outer", "textobjects", "Next method/function def start" },
  ["]c"] = { "goto_next_start", "@class.outer", "textobjects", "Next class start" },
  ["]i"] = { "goto_next_start", "@conditional.outer", "textobjects", "Next conditional start" },
  ["]l"] = { "goto_next_start", "@loop.outer", "textobjects", "Next loop start" },
  -- Query groups other than textobjects: nvim-treesitter's locals.scm and folds.scm
  ["]s"] = { "goto_next_start", "@local.scope", "locals", "Next scope" },
  ["]z"] = { "goto_next_start", "@fold", "folds", "Next fold" },

  ["]F"] = { "goto_next_end", "@call.outer", "textobjects", "Next function call end" },
  ["]M"] = { "goto_next_end", "@function.outer", "textobjects", "Next method/function def end" },
  ["]C"] = { "goto_next_end", "@class.outer", "textobjects", "Next class end" },
  ["]I"] = { "goto_next_end", "@conditional.outer", "textobjects", "Next conditional end" },
  ["]L"] = { "goto_next_end", "@loop.outer", "textobjects", "Next loop end" },

  ["[f"] = { "goto_previous_start", "@call.outer", "textobjects", "Prev function call start" },
  ["[m"] = { "goto_previous_start", "@function.outer", "textobjects", "Prev method/function def start" },
  ["[c"] = { "goto_previous_start", "@class.outer", "textobjects", "Prev class start" },
  ["[i"] = { "goto_previous_start", "@conditional.outer", "textobjects", "Prev conditional start" },
  ["[l"] = { "goto_previous_start", "@loop.outer", "textobjects", "Prev loop start" },

  ["[F"] = { "goto_previous_end", "@call.outer", "textobjects", "Prev function call end" },
  ["[M"] = { "goto_previous_end", "@function.outer", "textobjects", "Prev method/function def end" },
  ["[C"] = { "goto_previous_end", "@class.outer", "textobjects", "Prev class end" },
  ["[I"] = { "goto_previous_end", "@conditional.outer", "textobjects", "Prev conditional end" },
  ["[L"] = { "goto_previous_end", "@loop.outer", "textobjects", "Prev loop end" },
}

return {
  "nvim-treesitter/nvim-treesitter-textobjects",
  branch = "main",
  event = { "BufReadPre", "BufNewFile" },
  config = function()
    require("nvim-treesitter-textobjects").setup({
      -- Automatically jump forward to textobj, similar to targets.vim
      select = { lookahead = true },
      move = { set_jumps = true }, -- whether to set jumps in the jumplist
    })

    local select = require("nvim-treesitter-textobjects.select")
    local swap = require("nvim-treesitter-textobjects.swap")
    local move = require("nvim-treesitter-textobjects.move")

    -- Map per buffer, and only for languages with textobject queries (as master
    -- did), so the keys keep their defaults elsewhere (e.g. ]l for the loclist)
    -- and override ftplugin mappings of the same keys.
    vim.api.nvim_create_autocmd("FileType", {
      group = vim.api.nvim_create_augroup("wildo_textobjects", { clear = true }),
      callback = function(args)
        local lang = vim.treesitter.language.get_lang(vim.bo[args.buf].filetype)
        if not lang or not vim.treesitter.language.add(lang) then
          return
        end
        local ok, query = pcall(vim.treesitter.query.get, lang, "textobjects")
        if not (ok and query) then
          return
        end

        local function map(modes, lhs, rhs, desc)
          vim.keymap.set(modes, lhs, rhs, { buffer = args.buf, desc = desc })
        end
        for lhs, s in pairs(selects) do
          map({ "x", "o" }, lhs, function() select.select_textobject(s[1], "textobjects") end, s[2])
        end
        for lhs, s in pairs(swaps) do
          map("n", lhs, function() swap[s[1]](s[2]) end, s[3])
        end
        for lhs, m in pairs(moves) do
          map({ "n", "x", "o" }, lhs, function() move[m[1]](m[2], m[3]) end, m[4])
        end
      end,
    })

    local ts_repeat_move = require("nvim-treesitter-textobjects.repeatable_move")

    -- vim way: ; goes to the direction you were moving.
    vim.keymap.set({ "n", "x", "o" }, ";", ts_repeat_move.repeat_last_move)
    vim.keymap.set({ "n", "x", "o" }, ",", ts_repeat_move.repeat_last_move_opposite)

    -- Optionally, make builtin f, F, t, T also repeatable with ; and ,
    vim.keymap.set({ "n", "x", "o" }, "f", ts_repeat_move.builtin_f_expr, { expr = true })
    vim.keymap.set({ "n", "x", "o" }, "F", ts_repeat_move.builtin_F_expr, { expr = true })
    vim.keymap.set({ "n", "x", "o" }, "t", ts_repeat_move.builtin_t_expr, { expr = true })
    vim.keymap.set({ "n", "x", "o" }, "T", ts_repeat_move.builtin_T_expr, { expr = true })
  end,
}
