;;; init.el -*- lexical-binding: t -*-

(setq custom-file "~/.config/emacs/custom.el")

;; Straight reads straight/versions/default.el when cloning repositories.
;; After updating packages, run M-x straight-freeze-versions.
(setq straight-use-package-by-default t)
(defvar bootstrap-version)
(let ((bootstrap-file (expand-file-name "straight/repos/straight.el/bootstrap.el"
                                        user-emacs-directory))
      (bootstrap-version 7))
  (unless (file-exists-p bootstrap-file)
    (with-current-buffer
        (url-retrieve-synchronously
         "https://raw.githubusercontent.com/radian-software/straight.el/develop/install.el"
         'silent 'inhibit-cookies)
      (goto-char (point-max))
      (eval-print-last-sexp)))
  (load bootstrap-file nil 'nomessage))

(require 'use-package)

;; UI and editing defaults
(setq inhibit-startup-message t
      ring-bell-function 'ignore
      make-backup-files nil
      auto-save-default nil
      split-height-threshold nil
      split-width-threshold 0)

(scroll-bar-mode -1)
(tool-bar-mode -1)
(tooltip-mode -1)
(menu-bar-mode -1)
(blink-cursor-mode -1)

;; Make ESC quit prompts
(global-set-key (kbd "<escape>") 'keyboard-escape-quit)

;; Indentation and wrapping
(setq-default indent-tabs-mode nil
              tab-width 4
              c-basic-offset 4
              word-wrap t
              line-spacing 4)
(setf (alist-get 'continuation fringe-indicator-alist) '(nil nil))

;; Line numbers and scrolling
(column-number-mode 1)
(setq display-line-numbers-type 'relative
      scroll-margin 8)
(global-display-line-numbers-mode 1)
(dolist (mode '(org-mode-hook
                term-mode-hook
                shell-mode-hook
                eshell-mode-hook))
  (add-hook mode (lambda () (display-line-numbers-mode 0))))

;; Font
(set-face-attribute 'default nil :font "Inconsolata" :height 200)

;; Built-in fuzzy minibuffer completion, keybinding hints, and tree-sitter modes
(fido-vertical-mode 1)
(which-key-mode 1)
(setq treesit-enabled-modes t)

(defun my-fido--open-with-display-action (action)
  "Select the current Fido candidate and display the opened buffer using ACTION."
  (let ((orig-obey switch-to-buffer-obey-display-actions)
        (orig-action display-buffer-overriding-action)
        (cleanup nil))
    (setq cleanup
          (lambda ()
            (setq switch-to-buffer-obey-display-actions orig-obey
                  display-buffer-overriding-action orig-action)
            (remove-hook 'post-command-hook cleanup)))
    (setq switch-to-buffer-obey-display-actions t
          display-buffer-overriding-action
          (list (lambda (buffer alist)
                  (funcall cleanup)
                  (funcall action buffer alist))))
    (add-hook 'post-command-hook cleanup)
    (icomplete-fido-ret)))

(defun my-fido-open-vsplit ()
  "Open the selected Fido candidate in a vertical split."
  (interactive)
  (my-fido--open-with-display-action
   (lambda (buffer alist)
     (window--display-buffer buffer (split-window-right) 'window alist))))

(defun my-fido-open-hsplit ()
  "Open the selected Fido candidate in a horizontal split."
  (interactive)
  (my-fido--open-with-display-action
   (lambda (buffer alist)
     (window--display-buffer buffer (split-window-below) 'window alist))))

(with-eval-after-load 'icomplete
  (define-key icomplete-vertical-mode-minibuffer-map (kbd "C-v") #'my-fido-open-vsplit)
  (define-key icomplete-vertical-mode-minibuffer-map (kbd "C-s") #'my-fido-open-hsplit))

;; Evil (Vim emulation)
(use-package evil
  :init
  (setq evil-want-integration t
        evil-want-keybinding nil
        evil-want-C-u-scroll t
        evil-vsplit-window-right t
        evil-split-window-below t
        evil-kill-on-visual-paste nil
        evil-insert-state-cursor 'box)
  :config
  (evil-mode 1)
  (evil-set-undo-system 'undo-redo)
  (define-key evil-insert-state-map (kbd "C-g") 'evil-normal-state)
  (define-key evil-insert-state-map (kbd "C-h") 'evil-delete-backward-char-and-join)
  (define-key evil-normal-state-map (kbd "<C-i>") 'evil-jump-forward)
  (evil-global-set-key 'motion "j" 'evil-next-visual-line)
  (evil-global-set-key 'motion "k" 'evil-previous-visual-line)

  (evil-define-command my-shift-selection (count)
    "Shift the selected lines and reselect them."
    (interactive "<vc>")
    (let ((shift (if (eq last-command-event ?<) #'evil-shift-left #'evil-shift-right)))
      (funcall shift evil-visual-beginning evil-visual-end count)
      (evil-visual-restore)))
  (evil-global-set-key 'visual "<" #'my-shift-selection)
  (evil-global-set-key 'visual ">" #'my-shift-selection)

  (evil-define-command my-scroll-and-center (count)
    "Scroll by an Evil half page or COUNT lines, then center the cursor."
    :repeat nil
    (interactive "<c>")
    (if (eq last-command-event ?\C-d)
        (evil-scroll-down count)
      (evil-scroll-up count))
    (recenter))
  (evil-global-set-key 'normal (kbd "C-d") #'my-scroll-and-center)
  (evil-global-set-key 'normal (kbd "C-u") #'my-scroll-and-center)

  ;; Make :q/:wq kill the buffer and window instead of quitting Emacs
  (global-set-key [remap evil-quit] 'kill-buffer-and-window))

(use-package evil-collection
  :after evil
  :config
  (evil-collection-init))

;; Leader keybindings
(use-package general
  :config
  (general-evil-setup t)
  (general-create-definer my-leader-def
    :states '(normal visual motion emacs insert)
    :prefix "SPC")
  (my-leader-def
    :states 'normal
    :keymaps 'override
    "p" '(execute-extended-command :wk "Run command"))
  (my-leader-def
    :states 'visual
    :keymaps 'override
    "p" '(evil-paste-before :wk "Paste and keep register"))
  (my-leader-def
    :states '(normal visual)
    :keymaps 'override
    ;; Projects
    "a"  '(:ignore t :wk "Projects")
    "ag" '(project-switch-project :wk "Switch project")
    ;; Compile
    "ds" '(compile :wk "Compile")
    "dp" '(project-compile :wk "Compile project")
    "dg" '(recompile :wk "Recompile")
    ;; Find (uses built-in fido-vertical-mode)
    "f"   '(:ignore t :wk "Find")
    "ff"  '(project-find-file :wk "Find project file")
    "fg"  '(project-find-regexp :wk "Search project")
    "fb"  '(switch-to-buffer :wk "Find buffer")
    "f;"  '(execute-extended-command :wk "Find command")
    "fh"  '(:ignore t :wk "Help")
    "fhv" '(describe-variable :wk "Describe variable")
    "fhx" '(describe-command :wk "Describe command")
    "fhp" '(describe-package :wk "Describe package")
    ;; Git
    "h"  '(:ignore t :wk "Git")
    "hb" '(magit-blame-addition :wk "Blame")
    "hd" '(magit-status :wk "Magit status")
    "hp" '(diff-hl-show-hunk :wk "Preview hunk")
    "hr" '(diff-hl-revert-hunk :wk "Revert hunk")
    "hs" '(diff-hl-stage-dwim :wk "Stage hunk/selection"))
  (general-nmap
    :states '(normal)
    :keymaps 'override
    "]d" 'flymake-goto-next-error
    "[d" 'flymake-goto-prev-error
    "]q" 'next-error
    "[q" 'previous-error)
  (global-set-key (kbd "C-=") 'text-scale-increase)
  (global-set-key (kbd "C--") 'text-scale-decrease))

;; Git
(use-package diff-hl
  :after evil
  :config
  (global-diff-hl-mode 1)
  (diff-hl-flydiff-mode 1)
  (unless (display-graphic-p)
    (diff-hl-margin-mode 1))
  (add-hook 'magit-post-refresh-hook #'diff-hl-magit-post-refresh)
  (evil-define-minor-mode-key 'normal 'diff-hl-mode
    "]c" #'diff-hl-next-hunk
    "[c" #'diff-hl-previous-hunk))

(use-package magit
  :commands (magit-status magit-blame-addition))

;; Theme
(let ((mone-theme-dir (expand-file-name "~/dev/mone/extras/emacs")))
  (when (file-directory-p mone-theme-dir)
    (add-to-list 'custom-theme-load-path mone-theme-dir)
    (load-theme 'mone-river-light t)))

;; Modeline
(use-package doom-modeline
  :init
  (setq doom-modeline-icon nil
        doom-modeline-buffer-file-name-style 'relative-from-project
        doom-modeline-buffer-encoding 'nondefault
        doom-modeline-indent-info t
        doom-modeline-percent-position nil)
  (doom-modeline-mode 1)
  :config
  (doom-modeline-def-modeline 'main
    '(bar modals vcs check matches buffer-info remote-host selection-info)
    '(compilation buffer-position buffer-encoding major-mode lsp indent-info)))

;; Org and Markdown
(add-hook 'org-mode-hook #'visual-line-mode)
(add-hook 'org-mode-hook #'org-indent-mode)

(use-package markdown-mode
  :mode (("\\.md\\'" . gfm-mode)
         ("\\.markdown\\'" . gfm-mode))
  :init
  (setq markdown-header-scaling t))
