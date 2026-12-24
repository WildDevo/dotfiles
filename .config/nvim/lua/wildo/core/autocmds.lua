local augroup = vim.api.nvim_create_augroup("wildo", { clear = true })

-- Reload files changed outside nvim (e.g. by Claude in another tmux pane).
-- nvim already checks when its pane regains focus (tmux has focus-events on).
-- This covers changes made while you're still looking at nvim: check when
-- entering a buffer and after a moment without typing (CursorHold, see
-- 'updatetime').
vim.api.nvim_create_autocmd({ "BufEnter", "CursorHold", "TermClose", "TermLeave" }, {
  group = augroup,
  callback = function()
    -- :checktime errors in the command-line window; nofile buffers have no file
    if vim.fn.getcmdwintype() == "" and vim.o.buftype ~= "nofile" then
      vim.cmd("checktime")
    end
  end,
})

-- Say so when that happens, so a reload is never silent.
vim.api.nvim_create_autocmd("FileChangedShellPost", {
  group = augroup,
  callback = function(ev)
    vim.notify("Reloaded " .. vim.fn.fnamemodify(ev.file, ":~:.") .. " (changed outside nvim)", vim.log.levels.INFO)
  end,
})
