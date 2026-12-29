-- Commenting is built into Neovim: gcc toggles a line, gc + motion a range,
-- gc in visual mode the selection. ts-context-commentstring only picks the
-- comment style for embedded languages (e.g. {/* */} in JSX, // in its JS).
return {
  "JoosepAlviste/nvim-ts-context-commentstring",
  event = { "BufReadPre", "BufNewFile" },
  opts = { enable_autocmd = false }, -- computed when commenting, not on CursorHold
  init = function()
    -- Neovim's gc asks for 'commentstring' here; answer for the language under
    -- the cursor, and fall back to the filetype's own when there's no parser.
    local get_option = vim.filetype.get_option
    ---@diagnostic disable-next-line: duplicate-set-field
    vim.filetype.get_option = function(filetype, option)
      return option == "commentstring"
          and require("ts_context_commentstring.internal").calculate_commentstring()
        or get_option(filetype, option)
    end
  end,
}
