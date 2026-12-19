#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]\$ '

export SUDO_EDITOR=/usr/bin/nvim
export EDITOR=/usr/bin/nvim
export VISUAL=/usr/bin/nvim

# >>> Codex installer >>>
export PATH="/home/user/.local/bin:$PATH"
# <<< Codex installer <<<


alias copy='xclip -selection clipboard'
alias vim='nvim'
