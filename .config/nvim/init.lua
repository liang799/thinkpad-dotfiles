-- Match the macOS .vimrc using Neovim's package manager (:packupdate).
vim.pack.add({
  "https://github.com/tpope/vim-sensible",
  "https://github.com/tpope/vim-commentary",
  "https://github.com/tpope/vim-surround",
  "https://github.com/tpope/vim-repeat", -- Repeat surround edits with .
  "https://github.com/itchyny/lightline.vim",
  -- Neovim handles syntax and filetypes. Sleuth detects indentation like Polyglot.
  "https://github.com/tpope/vim-sleuth",
  { src = "https://github.com/catppuccin/vim", name = "catppuccin" },
  "https://github.com/psliwka/vim-smoothie",
})

vim.opt.number = true
vim.opt.laststatus = 2
vim.opt.termguicolors = true
vim.g.lightline = { colorscheme = "catppuccin_frappe" }
vim.cmd.colorscheme("catppuccin_frappe")
