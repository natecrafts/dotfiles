# mise

## Useful commands

### Search for a tool

Search for a tool with a name:

```sh
mise search <tool>
```

Search for a tool with a name interactively:

```sh
mise search -i
```

List all available versions:

```sh
mise ls-remote <tool>
```

### Generate a lock file

Generate a lock file:

```sh
mise lock
```

Some options:

* `--global`: generate a global lock file at `~/.config/mise/mise.lock`.
* `--dry-run`: preview the changes without writing to the lock file.

### Install tools from config file

Install all tools from the both the global and local `config.toml` file:

```sh
mise install
```

Tools are installed under `~/.local/share/mise`.

### Install single tool

Install a tool and also add it to `config.toml`:

```sh
mise use <tool>@<version>
```

### Uninstall single tool

Remove a tool from `config.toml`

```sh
mise unuse <tool>@<version>
```
