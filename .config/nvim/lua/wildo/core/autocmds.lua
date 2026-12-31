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

-- Say what happened, so a reload is never silent. This fires after any outside
-- change, including when nvim asked and you kept your unsaved edits.
vim.api.nvim_create_autocmd("FileChangedShellPost", {
  group = augroup,
  callback = function(ev)
    local path = vim.api.nvim_buf_get_name(ev.buf)
    local name = vim.fn.fnamemodify(path, ":~:.")
    if not vim.uv.fs_stat(path) then
      vim.notify(name .. " was deleted outside nvim", vim.log.levels.WARN)
    elseif vim.bo[ev.buf].modified then
      vim.notify(name .. " changed outside nvim; kept your unsaved edits", vim.log.levels.WARN)
    else
      vim.notify("Reloaded " .. name .. " (changed outside nvim)", vim.log.levels.INFO)
    end
  end,
})
