local keys = {
    diagnostic = {
        prev = "[d",
        next = "]d",
    },
    find = {
        command_history = "<Leader>fP",
        commands = "<Leader>f;",
        git_files = "<Leader>ff",
        files = "<Leader>fF",
        git_grep = "<Leader>fg",
        grep = "<Leader>fG",
        help_tags = "<Leader>fh",
        resume = "<Leader>fo",
    },
    git = {
        diffview = "<Leader>hd",
        preview = "<Leader>hp",
        reset = "<Leader>hr",
        stage = "<Leader>hs",
        blame = "<Leader>hb",
        -- nav
        prev_hunk = "[c",
        next_hunk = "]c",
    },
    view = {
        filetree = "<Leader>ve",
        quickfixlist = "<Leader>vq",
        loclist = "<Leader>vl",
    },
    lsp = {
        code_actions = "<Leader>ga",
        definition = "<Leader>gd",
        declaration = "<Leader>gD",
        implementation = "<Leader>gi",
        hover = "<Leader>gk",
        signature_help = "<C-k>",
        rename = "<Leader>gr",
        type_definition = "<Leader>gt",
        usages = "<Leader>gu",
        line_diagnostic = "<Leader>gl",
        inlay_hint_toggle = "<Leader>gn",
    },
    quickfix = {
        prev = "[q",
        next = "]q",
    },
}

-- Leader keys
vim.g.mapleader = vim.keycode("<Space>")
vim.g.maplocalleader = vim.keycode("<Space>")
-- Clipboard
vim.opt.clipboard = { "unnamed", "unnamedplus" }
-- Indentation
vim.keymap.set("v", "<", "<gv")
vim.keymap.set("v", ">", ">gv")

if vim.g.vscode then
    local vscode = require("vscode-neovim")
    -- find
    vim.keymap.set("n", keys.find.files, function()
        vscode.call("workbench.action.quickOpen")
    end)
    vim.keymap.set("n", keys.find.git_grep, function()
        vscode.call("workbench.action.findInFiles")
    end)
    vim.keymap.set("n", keys.find.commands, function()
        vscode.call("workbench.action.showCommands")
    end)
    -- lsp
    vim.keymap.set("n", keys.lsp.code_actions, function()
        vscode.call("editor.action.codeAction")
    end)
    vim.keymap.set("n", keys.lsp.definition, function()
        vscode.call("editor.action.revealDefinition")
    end)
    vim.keymap.set("n", keys.lsp.declaration, function()
        vscode.call("editor.action.goToDeclaration")
    end)
    vim.keymap.set("n", keys.lsp.implementation, function()
        vscode.call("editor.action.goToImplementation")
    end)
    vim.keymap.set("n", keys.lsp.hover, function()
        vscode.call("editor.action.showHover")
    end)
    vim.keymap.set("n", keys.lsp.rename, function()
        vscode.call("editor.action.rename")
    end)
    vim.keymap.set("n", keys.lsp.type_definition, function()
        vscode.call("editor.action.goToTypeDefinition")
    end)
    vim.keymap.set("n", keys.lsp.usages, function()
        vscode.call("editor.action.goToReferences")
    end)
    -- git
    vim.keymap.set("n", keys.git.next_hunk, function()
        vscode.call("workbench.action.editor.nextChange")
    end)
    vim.keymap.set("n", keys.git.prev_hunk, function()
        vscode.call("workbench.action.editor.previousChange")
    end)
    -- view
    vim.keymap.set("n", keys.view.filetree, function()
        vscode.call("workbench.action.toggleSidebarVisibility")
    end)
    return
end

local os_uname = vim.loop.os_uname()
local os_name = nil
local os_release = nil
local is_on_windows = false
local is_on_linux = false
local is_on_mac = false
local is_on_wsl2 = false
if os_uname then
    os_name = os_uname.sysname
    os_release = os_uname.release
    is_on_windows = (string.find(string.lower(os_name), "windows") ~= nil)
    is_on_linux = (os_name == "Linux")
    is_on_mac = (os_name == "Darwin")
    is_on_wsl2 = (is_on_linux and string.find(os_release, "WSL2") ~= nil)
end
_ = is_on_mac
_ = is_on_wsl2
_ = is_on_windows

-- Line numbers
vim.opt.number = true
vim.opt.relativenumber = true
-- Indentation
vim.opt.autoindent = true
vim.opt.tabstop = 4
vim.opt.shiftwidth = 4
vim.opt.softtabstop = 4
vim.opt.expandtab = true
-- Characters
vim.opt.list = true
vim.opt.listchars = {
    tab = "» ",
    trail = "␣",
    extends = "▶",
    precedes = "◀",
    -- eol = "⏎",
}
vim.opt.fillchars = {
    -- Remove the tilde symbols at the end of buffers
    eob = " ",
    -- For folding
    fold = " ",
    foldopen = "",
    foldsep = " ",
    foldclose = "",
}
-- Error bells
vim.opt.errorbells = false
-- Split
vim.opt.splitbelow = true
vim.opt.splitright = true
-- Scrolling
vim.opt.scrolloff = 8
-- Undo files
vim.opt.swapfile = false
vim.opt.backup = false
vim.opt.undodir = vim.fs.joinpath(vim.fn.stdpath("data"), "undodir")
vim.opt.undofile = true
-- Wrap
vim.opt.linebreak = true
-- Highlight search
vim.opt.hlsearch = false
-- Cursor
vim.opt.guicursor = ""
-- Mouse -- useful for resizing splits
vim.opt.mouse = "a"
-- Load project-wise vim settings
vim.opt.exrc = true
-- Backspace issue
vim.opt.backspace = { "indent", "eol", "start" }
-- Termcolor
vim.opt.termguicolors = true
-- Buffers
vim.opt.hidden = true
-- Latex
vim.g.tex_flavor = "latex"
-- Syntax-highlight lua in vimscript
vim.g.vimsyn_embed = "l"
-- Increases signcolumn width for gitsigns and diagnostics
vim.opt.signcolumn = "auto:2"
-- Global status bar
vim.opt.laststatus = 3
-- Filtering quickfix
vim.cmd.packadd("cfilter")

vim.api.nvim_create_user_command("NL", function()
    -- CRLF to LF
    vim.cmd([[%s/\r\n/\r/e]])
    -- Trailing whitespaces
    vim.cmd([[%s/ *$//e]])
end, {})
-- Reload init.lua
-- vim.keymap.set("n", "<F12>", ":luafile ~/.config/nvim/init.lua<CR>")
-- Quickfix list
vim.keymap.set("n", keys.quickfix.prev, "<Cmd>cprevious<CR>")
vim.keymap.set("n", keys.quickfix.next, "<Cmd>cnext<CR>")
-- Smart dd: if empty line, delete without overriding the "" register
vim.keymap.set("n", "dd", function()
    if vim.api.nvim_get_current_line():match("^%s*$") then
        return '"_dd'
    else
        return "dd"
    end
end, { noremap = true, expr = true })
-- Move block
vim.keymap.set("v", "J", ":m '>+1<CR>gv=gv")
vim.keymap.set("v", "K", ":m '<-2<CR>gv=gv")
-- Keep cursor in the same position while doing line-appending
vim.keymap.set("n", "J", "mzJ`z")
-- Center the cursor vertically when using C-u/d
vim.keymap.set("n", "<C-d>", "<C-d>zz")
vim.keymap.set("n", "<C-u>", "<C-u>zz")
-- Paste over a selection without losing the paste register
vim.keymap.set("x", "<Leader>p", [["_dP]])
-- Copy path to current file to clipboard
vim.keymap.set("n", "\\cp", function()
    vim.cmd('let @+=expand("%:p")')
    vim.notify("Copied current file path to clipboard.")
end)

local pack_group = vim.api.nvim_create_augroup("pack_hooks", { clear = true })
vim.api.nvim_create_autocmd("PackChanged", {
    group = pack_group,
    callback = function(ev)
        local name = ev.data.spec.name
        local kind = ev.data.kind
        -- Handle plugins with specific set-up step here.
        _ = name
        _ = kind
    end,
})

-- Plugin: catppuccin
-- neovim also has 'catppuccin' as a built-in colorscheme.
-- vim.cmd.colorscheme("catppuccin")
vim.pack.add({
    {
        src = "https://github.com/catppuccin/nvim",
        name = "catppuccin",
        version = "v2.0.0",
    },
})
require("catppuccin").setup({
    flavour = "auto", -- latte, frappe, macchiato, mocha
    background = {
        light = "latte",
        dark = "frappe",
    },
})
vim.cmd.colorscheme("catppuccin-nvim")


-- Plugin: gitsigns - git indicators
vim.pack.add({
    {
        src = "https://github.com/lewis6991/gitsigns.nvim",
        version = "af9d944f1975414b5642cc189fb80af65f04d547",
    },
})
require("gitsigns").setup({
    on_attach = function(bufnr)
        local gs = require("gitsigns")
        local git_keys = keys.git

        local function map(mode, l, r, desc)
            vim.keymap.set(mode, l, r, { buffer = bufnr, desc = desc })
        end

        local next_hunk = function()
            if vim.wo.diff then
                -- Fallback to neovim's diff navigation
                vim.cmd.normal({ vim.v.count1 .. "]c", bang = true })
            else
                gs.nav_hunk("next")
            end
        end
        local prev_hunk = function()
            if vim.wo.diff then
                -- Fallback to neovim's diff navigation
                vim.cmd.normal({ vim.v.count1 .. "[c", bang = true })
            else
                gs.nav_hunk("prev")
            end
        end

        map("n", git_keys.next_hunk, next_hunk, "next hunk")
        map("n", git_keys.prev_hunk, prev_hunk, "prev hunk")
        map("n", git_keys.preview, gs.preview_hunk, "preview hunk")
        map("n", git_keys.reset, gs.reset_hunk, "reset hunk")
        map("v", git_keys.reset, function()
            gs.reset_hunk({ vim.fn.line("."), vim.fn.line("v") })
        end, "reset selected lines")
        map("n", git_keys.stage, gs.stage_hunk, "stage/unstage hunk")
        map("v", git_keys.stage, function()
            gs.stage_hunk({ vim.fn.line("."), vim.fn.line("v") })
        end, "stage/unstage selected lines")
    end,
})
vim.keymap.set("n", keys.git.blame, "<Cmd>Gitsigns blame<CR>")

-- Plugin: quicker - better quick-fix list
vim.pack.add({
    {
        src = "https://github.com/stevearc/quicker.nvim",
        version = "v1.5.1",
    },
})

vim.keymap.set("n", keys.view.quickfixlist, function()
    require("quicker").toggle()
end, { desc = "Toggle quickfix" })
vim.keymap.set("n", keys.view.loclist, function()
    require("quicker").toggle({ loclist = true })
end, { desc = "Toggle loclist" })

require("quicker").setup({
    keys = {
        {
            ">",
            function()
                require("quicker").expand({
                    before = 2,
                    after = 2,
                    add_to_existing = true,
                })
            end,
            desc = "Expand quickfix context",
        },
        {
            "<",
            function()
                require("quicker").collapse()
            end,
            desc = "Collapse quickfix context",
        },
    },
})

-- Plugin: fzf-lua - picker/fuzzy finder
vim.pack.add({
    {
        src = "https://github.com/ibhagwan/fzf-lua",
        version = "eabc3960f3b6748f4d799ab7d5774538b5150f4c",
    },
})

-- Set up and return an instance of fzf-lua. This is mostly for lazy-loading to
-- avoid paying fzf-lua's rather high startup cost until necessary.
-- While creating keymaps, call this inside a wrapper function
-- (e.g. `function() get_fzf_lua().files() end`)
-- rather than passing `get_fzf_lua().files` directly.
local function get_fzf_lua()
    local fzf_lua = require("fzf-lua")
    fzf_lua.setup({
        "telescope",
        fzf_colors = {
            ["bg+"] = { "bg", "Visual" },
            ["fg+"] = { "fg", "Normal" },
        },
    })
    return fzf_lua
end

vim.keymap.set("n", keys.find.git_files, function()
    get_fzf_lua().git_files()
end, {})
vim.keymap.set("n", keys.find.files, function()
    get_fzf_lua().files()
end, {})
vim.keymap.set("n", keys.find.git_grep, function()
    get_fzf_lua().live_grep({
        cmd = "git grep --line-number --column --color=always",
    })
end, {})
vim.keymap.set("n", keys.find.grep, function()
    get_fzf_lua().grep()
end, {})
vim.keymap.set("n", keys.find.resume, function()
    get_fzf_lua().resume()
end, {})
vim.keymap.set("n", keys.find.commands, function()
    get_fzf_lua().commands()
end, {})
vim.keymap.set("n", keys.find.help_tags, function()
    get_fzf_lua().help_tags()
end, {})

-- Plugin: blink.cmp - completion
vim.pack.add({
    {
        src = "https://github.com/saghen/blink.cmp",
        version = "v1.10.2",
    },
})
require("blink.cmp").setup({
    keymap = {
        preset = "super-tab",
        ["<C-y>"] = { "select_and_accept", "fallback" },
    },
})

-- Plugin: conform - formatting
vim.pack.add({
    {
        src = "https://github.com/stevearc/conform.nvim",
        version = "v9.1.0",
    },
})
require("conform").setup({
    notify_on_error = false,
    -- Run :ConformInfo to see available formatters.
    formatters_by_ft = {
        cpp = { "clang-format" },
        go = { "gofmt" },
        lua = { "stylua" },
        rust = { "rustfmt" },
        -- Run multiple formatters sequentially
        python = { "isort", "black" },
        -- Use a sub-list to run only the first available formatter
        javascript = { "prettierd", "prettier", stop_after_first = true },
        typescript = { "prettierd", "prettier", stop_after_first = true },
    },
})
local auto_format_filetypes = {
    go = true,
    lua = true,
}
vim.api.nvim_create_autocmd("BufWritePre", {
    group = vim.api.nvim_create_augroup("format_on_save", { clear = true }),
    callback = function(args)
        local filetype = vim.bo[args.buf].filetype
        if not auto_format_filetypes[filetype] then
            return
        end
        require("conform").format({ bufnr = args.buf })
    end,
})
vim.api.nvim_create_user_command("F", function()
    require("conform").format({ bufnr = 0 })
end, {})

-- Plugin: fidget - progress indicator
vim.pack.add({
    {
        src = "https://github.com/j-hui/fidget.nvim",
        version = "v2.0.0",
    },
})
vim.api.nvim_create_autocmd({ "LspAttach", "LspProgress" }, {
    group = vim.api.nvim_create_augroup("lazy_fidget", { clear = true }),
    once = true,
    callback = function()
        require("fidget").setup()
    end,
})

-- Plugin: nvim-lspconfig - default LSP server configurations
-- Use this to simplify configuring language server with "sane defaults".
-- We do not call require("lspconfig") directly anywhere, since nvim-lspconfig
-- ships per-server defaults as lsp/<server>.lua files on the runtimepath.
-- When vim.lsp.enable() is called and a matching filetype opens, Neovim
-- auto-loads those files lazily and merges any vim.lsp.config() overrides
-- below on top of them.
vim.pack.add({
    {
        src = "https://github.com/neovim/nvim-lspconfig",
    },
})

-- Configure LSP
vim.lsp.config("*", {
    capabilities = require("blink.cmp").get_lsp_capabilities(),
})

vim.lsp.config("lua_ls", {
    settings = {
        Lua = {
            runtime = { version = "LuaJIT" },
            completion = { callSnippet = "Replace" },
            telemetry = { enable = false },
            diagnostics = {
                globals = { "vim" },
                disable = { "missing-fields" },
            },
            workspace = {
                library = { vim.env.VIMRUNTIME },
                checkThirdParty = false,
            },
        },
    },
})

vim.lsp.enable({ "clangd", "lua_ls" })

local lsp_format_servers = {
    -- Add server names here to allow LSP formatting, e.g.:
    -- rust_analyzer = true,
}

vim.api.nvim_create_autocmd("LspAttach", {
    group = vim.api.nvim_create_augroup("my_lsp_attach", { clear = true }),
    callback = function(event)
        local client = vim.lsp.get_client_by_id(event.data.client_id)
        if client and not lsp_format_servers[client.name] then
            client.server_capabilities.documentFormattingProvider = false
            client.server_capabilities.documentRangeFormattingProvider = false
        end
        local nmap = function(key, func, desc)
            vim.keymap.set("n", key, func, { buffer = event.buf, desc = desc })
        end
        nmap(keys.lsp.definition, vim.lsp.buf.definition, "definition")
        nmap(keys.lsp.declaration, vim.lsp.buf.declaration, "declaration")
        nmap(keys.lsp.implementation, vim.lsp.buf.implementation, "implementation")
        nmap(keys.lsp.usages, vim.lsp.buf.references, "usages")
        nmap(keys.lsp.type_definition, vim.lsp.buf.type_definition, "type definition")
        nmap(keys.lsp.rename, vim.lsp.buf.rename, "rename")
        nmap(keys.lsp.code_actions, vim.lsp.buf.code_action, "code action")
        nmap(keys.lsp.hover, vim.lsp.buf.hover, "hover documentation")
        nmap(keys.lsp.signature_help, vim.lsp.buf.signature_help, "signature help")
        nmap(keys.lsp.line_diagnostic, vim.diagnostic.open_float, "line diagnostic")
        nmap(keys.diagnostic.prev, function()
            vim.diagnostic.jump({ count = -1, float = true })
        end, "prev diagnostic")
        nmap(keys.diagnostic.next, function()
            vim.diagnostic.jump({ count = 1, float = true })
        end, "next diagnostic")
        nmap("<Leader>g*", function()
            vim.cmd("e " .. vim.lsp.log.get_filename())
        end, "get log path")
    end,
})

-- Configure winbar
-- match the theming of the statusline
-- active buffer
vim.api.nvim_set_hl(0, "WinBar", { link = "StatusLine" })
-- inactive buffer
vim.api.nvim_set_hl(0, "WinBarNC", { link = "StatusLineNC" })

-- Neovim has no built-in helper to detect floating windows. Normal windows
-- have an empty `relative` field; floating windows set it to "editor", "win",
-- or "cursor" depending on what they are anchored to.
local function is_floating_win(winid)
    return vim.api.nvim_win_get_config(winid).relative ~= ""
end

local function update_winbar(winid)
    if not vim.api.nvim_win_is_valid(winid) then
        return
    end
    -- Skip floating windows so popups do not get a winbar
    if is_floating_win(winid) then
        return
    end

    local buf = vim.api.nvim_win_get_buf(winid)
    local name = vim.api.nvim_buf_get_name(buf)
    local label
    if name == "" then
        label = "[No Name]"
    else
        local cwd = vim.api.nvim_win_call(winid, vim.fn.getcwd)
        label = vim.fs.relpath(cwd, name) or name
    end

    -- Escape % characters as they are special in the winbar.
    -- Lua gsub also escapes % as %%.
    label = label:gsub("%%", "%%%%")
    -- See :help 'winbar' and :help 'statusline'.
    vim.wo[winid].winbar = " %<" .. label .. " %h%w%m%r"
end

local winbar_group = vim.api.nvim_create_augroup("custom_winbar", { clear = true })
vim.api.nvim_create_autocmd("BufWinEnter", {
    group = winbar_group,
    callback = function()
        update_winbar(vim.api.nvim_get_current_win())
    end,
})
vim.api.nvim_create_autocmd({ "BufFilePost", "DirChanged" }, {
    group = winbar_group,
    callback = function()
        for _, winid in ipairs(vim.api.nvim_list_wins()) do
            update_winbar(winid)
        end
    end,
})

-- Configure statusline
-- Disable showing mode in the message area
vim.opt.showmode = false
-- Maps the first character of Neovim's mode code (see :help mode())
-- to { label, highlight group } displayed on the left side of the statusline.
local mode_info = {
    n = { "NORMAL", "StatusLineModeNormal" },
    i = { "INSERT", "StatusLineModeInsert" },
    v = { "VISUAL", "StatusLineModeVisual" },
    V = { "V-LINE", "StatusLineModeVisual" },
    ["\22"] = { "V-BLOCK", "StatusLineModeVisual" }, -- <C-v>
    s = { "SELECT", "StatusLineModeVisual" },
    S = { "S-LINE", "StatusLineModeVisual" },
    ["\19"] = { "S-BLOCK", "StatusLineModeVisual" }, -- <C-s>
    R = { "REPLACE", "StatusLineModeReplace" },
    c = { "COMMAND", "StatusLineModeCommand" },
    t = { "TERMINAL", "StatusLineModeTerminal" },
}

local statusline_bg = vim.api.nvim_get_hl(0, { name = "StatusLine", link = false }).bg
local function set_statusline_hl(name, fg_group, bold)
    local fg = vim.api.nvim_get_hl(0, { name = fg_group, link = false }).fg
    vim.api.nvim_set_hl(0, name, { fg = fg, bg = statusline_bg, bold = bold })
end
set_statusline_hl("StatusLineModeNormal", "Directory", true)
set_statusline_hl("StatusLineModeInsert", "String", true)
set_statusline_hl("StatusLineModeVisual", "Keyword", true)
set_statusline_hl("StatusLineModeReplace", "DiagnosticError", true)
set_statusline_hl("StatusLineModeCommand", "DiagnosticWarn", true)
set_statusline_hl("StatusLineModeTerminal", "Special", true)
set_statusline_hl("StatusLineGitAdd", "GitSignsAdd")
set_statusline_hl("StatusLineGitChange", "GitSignsChange")
set_statusline_hl("StatusLineGitDelete", "GitSignsDelete")
set_statusline_hl("StatusLineDiagError", "DiagnosticError")
set_statusline_hl("StatusLineDiagWarn", "DiagnosticWarn")
set_statusline_hl("StatusLineDiagInfo", "DiagnosticInfo")
set_statusline_hl("StatusLineDiagHint", "DiagnosticHint")

local function update_statusline(mode)
    local left = {}

    -- Vi mode
    mode = mode or vim.api.nvim_get_mode().mode
    local info = mode_info[mode:sub(1, 1)]
    if info then
        table.insert(left, "%#" .. info[2] .. "#" .. info[1] .. "%*")
    else
        table.insert(left, mode:upper())
    end

    -- Branch
    local branch = vim.b.gitsigns_head
    if branch and branch ~= "" then
        branch = branch:gsub("%%", "%%%%")
        table.insert(left, branch)
    end

    -- Diff status
    local dict = vim.b.gitsigns_status_dict
    if dict then
        local diff_parts = {}
        if dict.added and dict.added > 0 then
            table.insert(diff_parts, "%#StatusLineGitAdd#+" .. dict.added .. "%*")
        end
        if dict.changed and dict.changed > 0 then
            table.insert(diff_parts, "%#StatusLineGitChange#~" .. dict.changed .. "%*")
        end
        if dict.removed and dict.removed > 0 then
            table.insert(diff_parts, "%#StatusLineGitDelete#-" .. dict.removed .. "%*")
        end
        if #diff_parts > 0 then
            table.insert(left, table.concat(diff_parts, " "))
        end
    end

    -- Diagnostics
    local diag_counts = vim.diagnostic.count(0)
    local diag_parts = {}
    local diag_levels = {
        { vim.diagnostic.severity.ERROR, "StatusLineDiagError", "E" },
        { vim.diagnostic.severity.WARN, "StatusLineDiagWarn", "W" },
        { vim.diagnostic.severity.INFO, "StatusLineDiagInfo", "I" },
        { vim.diagnostic.severity.HINT, "StatusLineDiagHint", "H" },
    }
    for _, level in ipairs(diag_levels) do
        local count = diag_counts[level[1]] or 0
        if count > 0 then
            table.insert(
                diag_parts,
                "%#" .. level[2] .. "#" .. level[3] .. count .. "%*"
            )
        end
    end
    if #diag_parts > 0 then
        table.insert(left, table.concat(diag_parts, " "))
    end

    local right = {}

    -- Location
    table.insert(right, "%l:%c")

    -- Encoding: only show if differ from utf-8
    local enc = vim.bo.fileencoding
    if enc ~= "" and enc ~= "utf-8" then
        enc = enc:gsub("%%", "%%%%")
        table.insert(right, enc)
    end

    -- Line endings: only show if differ from unix/LF
    local ff = vim.bo.fileformat
    if ff ~= "" and ff ~= "unix" then
        local ff_label
        if ff == "dos" then
            ff_label = "CRLF"
        elseif ff == "mac" then
            ff_label = "CR"
        end
        table.insert(right, ff_label)
    end

    -- File type
    local ft = vim.bo.filetype
    if ft ~= "" then
        ft = ft:gsub("%%", "%%%%")
        table.insert(right, ft)
    end

    -- Active LSP clients
    local clients = vim.lsp.get_clients({ bufnr = 0 })
    if #clients > 0 then
        local names = {}
        for _, client in ipairs(clients) do
            local name = client.name:gsub("%%", "%%%%")
            table.insert(names, name)
        end
        table.sort(names)
        table.insert(right, table.concat(names, "/"))
    end

    -- Indentation
    local indent_width = vim.bo.shiftwidth
    if indent_width == 0 then
        indent_width = vim.bo.tabstop
    end
    local indent_kind = "tab"
    if vim.bo.expandtab then
        indent_kind = "sp"
    end
    table.insert(right, indent_kind .. ":" .. indent_width)

    vim.o.statusline = " "
        .. table.concat(left, " | ")
        .. "%="
        .. table.concat(right, " | ")
        .. " "
end

update_statusline()

--- Schedule a statusline refresh for the next event loop tick, skipping
--- floating windows and updates for buffers not shown in the active window.
---@param bufnr integer|nil Target buffer, or nil to skip the buffer check.
local function schedule_statusline_update(bufnr)
    -- Buffer-scoped autocmds (e.g. DiagnosticChanged, FileType) can run inside
    -- a temporary "autocmd window" or floating buffer, where both
    -- nvim_get_current_buf() and nvim_win_get_buf(0) temporarily match that
    -- background buffer (see :help nvim_exec_autocmds() and :help nvim_buf_call()).
    --
    -- Defer to the next event loop tick so that:
    -- 1. Neovim has exited any temporary window and restored the real active window.
    -- 2. In-progress state changes (e.g. LspDetach removing a client) have finished.
    vim.schedule(function()
        if is_floating_win(0) then
            return
        end
        if bufnr ~= nil and bufnr ~= vim.api.nvim_win_get_buf(0) then
            return
        end
        update_statusline()
    end)
end

local statusline_group =
    vim.api.nvim_create_augroup("custom_statusline", { clear = true })

vim.api.nvim_create_autocmd("ModeChanged", {
    group = statusline_group,
    callback = function()
        -- Neovim populates new_mode on vim.v.event for ModeChanged (see :help ModeChanged).
        update_statusline(vim.v.event["new_mode"])
    end,
})
vim.api.nvim_create_autocmd({ "BufEnter", "BufReadPost", "FileType" }, {
    group = statusline_group,
    callback = function(args)
        schedule_statusline_update(args.buf)
    end,
})
vim.api.nvim_create_autocmd("OptionSet", {
    group = statusline_group,
    pattern = {
        "fileencoding",
        "fileformat",
        "expandtab",
        "shiftwidth",
        "tabstop",
    },
    callback = function(args)
        -- OptionSet's pattern only matches the option name, not the buffer.
        -- schedule_statusline_update filters to the active normal window.
        schedule_statusline_update(args.buf)
    end,
})
vim.api.nvim_create_autocmd("User", {
    group = statusline_group,
    pattern = "GitSignsUpdate",
    callback = function(args)
        local bufnr = args.data and args.data.buffer
        schedule_statusline_update(bufnr)
    end,
})
vim.api.nvim_create_autocmd({ "LspAttach", "LspDetach" }, {
    group = statusline_group,
    callback = function(args)
        schedule_statusline_update(args.buf)
    end,
})
vim.api.nvim_create_autocmd("DiagnosticChanged", {
    group = statusline_group,
    callback = function(args)
        schedule_statusline_update(args.buf)
    end,
})

-- Configure integration with kitty.
-- Let the kitty file opener find this editor in its own tab.
if vim.env.KITTY_WINDOW_ID and vim.v.servername ~= "" then
    -- This autocmd is used to send messages to kitty to either set or unset
    -- the nvim_socket value of the current neovim instance.
    -- kitty uses the value of nvim_socket to enable opening files in this
    -- neovim instance with Ctrl+Shift+Click.
    vim.api.nvim_create_autocmd({
        -- Set nvim_socket value on these events.
        "VimEnter",
        "VimResume",
        -- Unset nvim_socket value on these events.
        "VimSuspend",
        "VimLeavePre",
    }, {
        group = vim.api.nvim_create_augroup("kitty_socket", { clear = true }),
        callback = function(event)
            local variable = "nvim_socket"
            if event.event == "VimEnter" or event.event == "VimResume" then
                variable = variable .. "=" .. vim.base64.encode(vim.v.servername)
            end
            -- \027] (ESC ]) starts the OSC command sent to kitty and \007
            -- (BEL) ends it.
            -- SetUserVar takes name=base64(value) to set a pane variable
            -- and just the name to clear it.
            -- See also
            -- - :help nvim_ui_send()
            -- - https://sw.kovidgoyal.net/kitty/mapping/#conditional-mappings-depending-on-the-state-of-the-focused-window
            vim.api.nvim_ui_send("\027]1337;SetUserVar=" .. variable .. "\007")
        end,
    })
end

-- Configure open a file at a line, at a line:col location, or with a range of lines.
-- Inspired by https://github.com/lewis6991/fileline.nvim
--
-- Both suffix styles support the same three locations.
--   main.lua:10      main.lua(10)      Jump to line 10.
--   main.lua:10:5    main.lua(10:5)    Jump to line 10, column 5.
--   main.lua:10-20   main.lua(10-20)   Select lines 10 through 20 in Visual Line mode.
--
-- Lines and byte columns start at 1. Clamp both line numbers to the file's
-- bounds before comparing them. Select the range only if the end comes
-- after the start. Otherwise jump to the start without entering Visual mode.
--
-- For a 200-line file, both suffix styles follow these rules.
--   main.lua:197-20    Reversed range. Jump to line 197.
--   main.lua:197-197   Equal endpoints. Jump to line 197.
--   main.lua:197-999   Select lines 197 through 200, inclusive.
--   main.lua:201-999   Both endpoints become 200. Jump to line 200.
--
-- Keep these forms in sync with LOCATION in kitty_open_file.py.
do
    local function parse_location(path)
        -- Strip the delimiters first. Both main.lua(10:5) and main.lua:10:5
        -- give us "main.lua" and "10:5". The shortest matching path (.-)
        -- keeps the column separator inside the location.
        local file, location = path:match("^(.+)%(([%d:%-]+)%)$")
        if not file then
            file, location = path:match("^(.-):([%d:%-]+)$")
        end
        if not location then
            return
        end

        -- Match the entire location so a partial range like "10-" is ignored.
        -- Return the path, starting line, optional column and optional end line.
        local line, column = location:match("^(%d+):(%d+)$")
        if column then
            return file, tonumber(line), tonumber(column)
        end
        local first, last = location:match("^(%d+)%-(%d+)$")
        if last then
            return file, tonumber(first), nil, tonumber(last)
        end
        if location:match("^%d+$") then
            return file, tonumber(location)
        end
    end

    local function open_location(event)
        local file, line, column, last = parse_location(event.file)
        if not file or vim.fn.filereadable(file) == 0 then
            return
        end

        vim.cmd.edit({ vim.fn.fnameescape(file), mods = { keepalt = true } })
        -- Let other BufNewFile callbacks finish before removing the placeholder.
        vim.schedule(function()
            if vim.api.nvim_buf_is_valid(event.buf) then
                vim.api.nvim_buf_delete(event.buf, {})
            end
        end)

        local count = vim.api.nvim_buf_line_count(0)
        local function clamp_line(row)
            return math.min(count, math.max(1, row))
        end

        local function jump(row, col)
            vim.api.nvim_win_set_cursor(0, { row, math.max(0, col - 1) })
            vim.cmd.normal({ "zv", bang = true })
        end

        line = clamp_line(line)
        last = last and clamp_line(last)
        jump(line, column or 1)
        if last and last > line then
            vim.cmd.normal({ "V", bang = true })
            jump(last, 1)
        end
        vim.cmd.normal({ "zz", bang = true })
    end

    -- If a file named "main.lua:10" exists, Neovim opens it literally.
    -- Otherwise BufNewFile lets us redirect to "main.lua" if it is readable.
    vim.api.nvim_create_autocmd("BufNewFile", {
        group = vim.api.nvim_create_augroup("file_location", { clear = true }),
        nested = true,
        callback = open_location,
    })
end

-- NOTE:
-- Profile start-up time with:
-- nvim --startuptime nvim-startuptime.log +qa
