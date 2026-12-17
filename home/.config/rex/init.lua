-- tmux prefix and pane controls
rex.bind("ctrl+a>ctrl+a", "pane.send_key", { key = "ctrl+a" })
rex.bind("ctrl+a>shift+'", "pane.split", { direction = "down" })
rex.bind("ctrl+a>shift+5", "pane.split", { direction = "right" })
rex.bind("ctrl+a>c", "client.tab.new")
-- Select tabs 1–9 directly, and use 0 for tab 10.
for index = 1, 10 do
    rex.bind("ctrl+a>" .. (index % 10), "client.tab.goto", { index = index })
end
rex.bind("ctrl+a>h", "pane.focus", { direction = "left" })
rex.bind("ctrl+a>ctrl+h", "pane.resize", { direction = "left" })
rex.bind("ctrl+a>j", "pane.focus", { direction = "down" })
rex.bind("ctrl+a>ctrl+j", "pane.resize", { direction = "down" })
rex.bind("ctrl+a>k", "pane.focus", { direction = "up" })
rex.bind("ctrl+a>ctrl+k", "pane.resize", { direction = "up" })
rex.bind("ctrl+a>l", "pane.focus", { direction = "right" })
rex.bind("ctrl+a>ctrl+l", "pane.resize", { direction = "right" })
rex.bind("ctrl+a>s", "session.switch")
rex.bind("ctrl+a>v", "pane.split", { direction = "right" })
rex.action({
    name = "close_focused_pane",
    title = "Close Pane or Final Tab",
    run = function(ctx)
        local session = assert(rex.session.view({ session_id = ctx.session_id }))
        if type(session.windows) ~= "table" then
            return
        end
        for _, window in ipairs(session.windows) do
            if window.window_id == session.active_window_id then
                local count = 0
                for _, layer in ipairs(window.layers) do
                    if type(layer.blocks) == "table" then
                        count = count + #layer.blocks
                    end
                end
                if count == 1 then
                    -- Close only the targeted pane, even when it is the last in its tab.
                    assert(rex.call("block.close", {
                        session_id = ctx.session_id,
                        block_id = assert(ctx.block_id or window.focused_block_id),
                        keep_last = false,
                        undoable = true,
                    }))
                    return
                end
                break
            end
        end
        rex.client.queue("pane.close", {})
    end,
})
rex.bind("ctrl+a>x", "close_focused_pane")
rex.bind("ctrl+a>ctrl+w", "pane.send_key", { key = "ctrl+w" })
rex.bind("ctrl+a>w", "pick_tab")

-- Repeat resizing until Enter or Escape
rex.mode("repeat", { exclusive = true })
rex.bind("ctrl+a>r", "client.mode.enter", { name = "repeat" })
rex.bind("repeat/enter", "client.mode.exit")
rex.bind("repeat/escape", "client.mode.exit")
rex.bind("repeat/ctrl+h", "pane.resize", { direction = "left" })
rex.bind("repeat/ctrl+j", "pane.resize", { direction = "down" })
rex.bind("repeat/ctrl+k", "pane.resize", { direction = "up" })
rex.bind("repeat/ctrl+l", "pane.resize", { direction = "right" })

local function list_projects()
    local bin = assert(os.getenv("HOME"), "HOME is unset") .. "/.local/bin/"
    local result = assert(rex.exec({ bin .. "python3", bin .. "project_finder.py" }))
    if not result.ok then
        error(result.stderr, 0)
    end
    return assert(rex.json.decode(result.stdout))
end

rex.action({
    name = "repo_session",
    title = "Open Git Repository Session",
    run = function(ctx)
        local items, paths = {}, {}
        for _, project in ipairs(list_projects()) do
            paths[project.label] = project.path
            items[#items + 1] = { id = project.label, title = project.label }
        end
        assert(#items > 0, "No Git repositories found in ~/dev")
        local label = rex.ui.pick({ title = "Open Git repository", items = items })
        if not label then
            return
        end
        local directory = assert(paths[label], "Unknown project")
        if label == "." then
            label = directory:match("[^/]+$") or "root"
        end

        local function find_session_positions()
            local current, target
            for i, session in ipairs(assert(rex.call("session.list")).sessions) do
                if session.session_id == ctx.session_id then
                    current = i
                end
                if session.label == label then
                    target = i
                end
            end
            return current, target
        end
        local current, target = find_session_positions()
        if not target then
            assert(rex.call("session.create", {
                label = label,
                initial_windows = {
                    {
                        layout = {
                            block = {
                                flavor = "com.superlogical.terminal.shell",
                                options = { cwd = directory },
                            },
                        },
                    },
                },
            }))
            current, target = find_session_positions()
        end
        assert(current and target, "Could not locate the session in Rex")
        local step = target > current and "session.next" or "session.previous"
        for i = 1, math.abs(target - current) do
            rex.client.queue(step, {})
        end
    end,
})
rex.bind("ctrl+a>g", "repo_session")

local function get_tab_title(window)
    if window.label and window.label ~= "" then
        return window.label
    end
    for _, layer in ipairs(window.layers or {}) do
        for _, block in ipairs(layer.blocks or {}) do
            if block.block_id == window.focused_block_id then
                if block.label and block.label ~= "" then
                    return block.label
                end
            end
        end
    end
    return "Untitled"
end

rex.action({
    name = "pick_tab",
    title = "Choose Numbered Tab",
    run = function(ctx)
        local function get_session_view()
            local session = assert(rex.session.view({ session_id = ctx.session_id }))
            if type(session.windows) ~= "table" then
                session.windows = {}
            end
            return session
        end
        local session = get_session_view()
        if #session.windows == 0 then
            return
        end
        local items = {}
        for index, window in ipairs(session.windows) do
            items[index] = {
                id = window.window_id,
                title = index .. "  " .. get_tab_title(window),
                detail = window.window_id == session.active_window_id and "Current"
                    or nil,
            }
        end
        local selected = rex.ui.pick({ title = "Choose tab", items = items })
        if not selected then
            return
        end
        -- Resolve the position again in case tabs moved while the picker was open.
        for index, window in ipairs(get_session_view().windows) do
            if window.window_id == selected then
                rex.client.queue("client.tab.goto", { index = index })
                return
            end
        end
    end,
})
