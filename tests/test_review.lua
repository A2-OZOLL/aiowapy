-- Headless regression test for navigating through a multi-file review.

local workspace = vim.fn.tempname()
vim.fn.mkdir(workspace, "p")

local files = {}
for index = 1, 6 do
    local old = workspace .. "/old" .. index
    local path = workspace .. "/new" .. index
    vim.fn.writefile({ "old" }, old)
    vim.fn.writefile({ "new" }, path)
    files[index] = {
        rel = "file" .. index,
        old = old,
        path = path,
        hunks = { { start = 1, ["end"] = 1 } },
    }
end

local manifest = workspace .. "/manifest.json"
vim.fn.writefile({ vim.json.encode({ workspace = workspace, files = files }) }, manifest)

local review = dofile("scripts/review.lua")
review.setup(manifest)

vim.schedule(function()
    for _ = 2, 6 do
        local ok, error_message = pcall(vim.cmd, "ReviewNext")
        if not ok then
            vim.api.nvim_err_writeln(error_message)
            vim.cmd("cquit 1")
            return
        end
    end
    local current = vim.api.nvim_buf_get_name(vim.api.nvim_win_get_buf(0))
    if current ~= files[6].path then
        vim.api.nvim_err_writeln("ReviewNext did not reach the sixth file: " .. current)
        vim.cmd("cquit 1")
        return
    end
    vim.cmd("qa!")
end)
