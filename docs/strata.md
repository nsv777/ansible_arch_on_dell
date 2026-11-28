# strata installation

The `strata` role is applied to the `laptop` inventory group.

Arch Linux installs `strata-bin` from the AUR. The package provides the binary
at `/usr/bin/strata`, the desktop entry, the application icon, and the system
`org.freedesktop.FileManager1` D-Bus service. The role removes the per-user
copies it installed previously so they do not shadow the package files. The AUR
package is not version-pinned; it upgrades through `pacman`.

Ubuntu keeps the manual installation: the official GitHub release archive is
downloaded, checksum-verified against a pinned version, and the binary is
installed to `~/.local/bin/strata`.

- Arch Linux and Ubuntu install the runtime dependencies via their package
  manager (`pacman` / `apt`).
- On Ubuntu, the role disables `kernel.apparmor_restrict_unprivileged_userns`
  (enabled by default since 24.04), which otherwise blocks bubblewrap from
  creating user namespaces and breaks the sandboxed image/PDF/archive previews.
- On Ubuntu, a desktop entry, application icon, and the
  `org.freedesktop.FileManager1` D-Bus service are installed per-user. Before
  installing Strata's service, the role removes any other per-user service that
  provides `org.freedesktop.FileManager1`; two providers for the same name are
  chosen arbitrarily.
- Strata settings are installed per-user at `~/.config/strata/settings.toml`,
  and Strata is set as the default `inode/directory` handler on both systems.
- Strata is registered as the XDG Desktop Portal FileChooser backend via
  `strata --install-portal`, so portal-aware apps use it for Open/Save dialogs.
- `xdg-desktop-portal` versions before 1.19 treat the configured fallback list
  as an unordered set, so the role selects only Strata for `FileChooser` there.
  After an upgrade, the role restores Strata's recorded fallback list without
  overwriting a user-modified preference.

Other distributions and architectures are rejected explicitly by the role.
