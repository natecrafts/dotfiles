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
    hunk = {
      preview = "<Leader>hp",
      reset = "<Leader>hr",
      stage = "<Leader>hs",
      undo_stage = "<Leader>hu",
      -- nav
      prev = "[c",
      next = "]c",
    },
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
  view = {
    filetree = "<Leader>ve",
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
  vim.keymap.set("n", keys.git.hunk.next, function()
    vscode.call("workbench.action.editor.nextChange")
  end)
  vim.keymap.set("n", keys.git.hunk.prev, function()
    vscode.call("workbench.action.editor.previousChange")
  end)
  -- view
  vim.keymap.set("n", keys.view.filetree, function()
    vscode.call("workbench.action.toggleSidebarVisibility")
  end)
  return
end

local os_uname = vim.loop.os_uname()
local os_name = os_uname.sysname
local os_release = os_uname.release
local is_on_windows = (string.find(string.lower(os_name), "windows") ~= nil)
local is_on_linux = (os_name == "Linux")
local is_on_mac = (os_name == "Darwin")
local is_on_wsl2 = (is_on_linux and string.find(os_release, "WSL2") ~= nil)
_ = is_on_mac
_ = is_on_wsl2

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
vim.keymap.set("n", keys.quickfix.prev, "<cmd>cprevious<CR>")
vim.keymap.set("n", keys.quickfix.next, "<cmd>cnext<CR>")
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

vim.cmd.colorscheme("catppuccin")
