# Hyprland decisions

## Waybar workspace layout indicator

The `custom/hyprland-layout` module displays the first two letters of the
active workspace's `tiledLayout` (`dw`, `ma`, `sc`, or `mo`). It polls
Hyprland's active-workspace JSON once per second and hides itself when no
layout is available. This follows the per-workspace layout switched by
`Alt+Tab`.

## Waybar startup and crash capture

Waybar is started from `hyprland.start` through `~/.local/bin/waybar-supervisor`,
not as a bare process. The supervisor restarts Waybar on exit while `Hyprland`
runs, waits one second between attempts, resets the attempt counter after a run
of at least 60 seconds, and stops after 30 attempts that keep failing. Waybar's
stderr is appended to `~/.local/state/waybar.log`, because a bare
`hl.exec_cmd("waybar")` leaves no trace of a crash and the bar stays dead until
the next session. Keep the loop in the script, not inline in `autostart.lua`.

Call scripts in `~/.local/bin` by their explicit `~/.local/bin/...` path from
Hyprland config. `PATH` gains that directory only in `~/.bashrc`, which never
runs when Ly launches Hyprland, so a bare script name fails silently while
`/usr/bin` commands keep working.

## Live config deployment

Never deploy a live file with `install`: it unlinks the destination and creates a
new inode. Hyprland watches each config file by inode and reloads on any event,
so it can reload in the window where the file is gone, fail with `module
modules.<name> not found`, and trip emergency mode because `hyprland.lua` aborted
before `require("modules.binds")`. Use `cp` (in-place rewrite) or an atomic
rename; Ansible's `copy` module already writes atomically.

## Compose key

Set `compose:ralt` in `input.kb_options` in `hyprland.lua`. Right Alt is free:
Caps Lock is already the us/ru layout toggle (`grp:caps_toggle`), so
`compose:caps` would collide. Type a Compose sequence as `RAlt + <dead key> +
<letter>`: `'` + `a` gives `á`, `~` + `n` gives `ñ`, `?` + `?` gives `¿`, and
`!` + `!` gives `¡`. Clients must support Compose through libxkbcommon; GTK
apps do. Check the applied option with `hyprctl getoption input:kb_options`.

## Hypridle startup

Start Hypridle from the `hyprland.start` callback. Do not enable its user
systemd service: GDM can start that service against its own Wayland compositor
before Hyprland starts, causing Hypridle to fail because the idle protocol is
not available. The callback starts it after Hyprland exposes the idle protocol.

For lid-close suspend, use `loginctl lock-session` as Hypridle's
`before_sleep_cmd`. This sends the D-Bus lock event to `lock_cmd`. Set
`inhibit_sleep = 3` so logind waits until Hyprlock confirms that it owns the
lock surface before suspending. Turn DPMS back on after wake.

## Media playback on idle and output removal

WirePlumber's `linking/mpris-pause.lua` runs by default
(`linking.pause-playback = true`). It sends MPRIS `Pause` to a player when its
output sink disappears, which happens when the Dell HDMI sink sleeps on DPMS
or when a Bluetooth speaker disconnects. Firefox's web player resumes on that
pause, so paused music started playing by itself; MPRIS tracing showed
WirePlumber sending `Pause` while playback flipped from paused to playing, and
setting `linking.pause-playback = false` kept it paused across DPMS off/on.
Disable the setting in `wireplumber.conf.d/90-no-pause-on-sink-removal.conf`.

The tradeoff is that WirePlumber no longer pauses players on sink removal; a
playing stream follows the next available sink instead. Idle and lock handle
the unwanted playback explicitly: the hypridle DPMS listener and `~/.local/bin/lock`
call `playerctl stop`. Use `stop`, not `pause`, so no paused track is left for
the web player to restore.

## External monitor identity

Identify the Dell S2722QC by its EDID model instead of its DisplayPort connector.
Connector names can change between `DP-1`, `DP-3`, and other ports.

Hyprland's Lua monitor object does not expose `model` directly. Use the
`desc:Dell Inc. DELL S2722QC` selector for static rules, match `DELL S2722QC`
inside `monitor.description` in callbacks.

Built-in panel parameters use a `desc:<description>` selector generated from
the panel connected as `eDP-1`. This lets each laptop use its own EDID and
preferred resolution. Runtime disable and enable operations use the stable
built-in output name `eDP-1`.

The `Chimei Innolux Corporation 0x140A` panel uses scale `1`. Other built-in
panel descriptions use automatic scaling.

## External monitor mode application

Pin the S2722QC to `3840x2160@60` at scale `1.67`, not `1.75`. Scales must
produce integer logical pixels: `3840x2160 / 1.75 = 2194.29x1234.29` is
invalid, so Hyprland replaces it with `1.6667` and shows an "invalid scale"
notification. `1.67` snaps to the same clean divisor without the notification.

If DRM rejects the 4K60 modeset while the internal panel is still on, Hyprland
can fall back to `2560x1440` while keeping the original rule cached. Submitting
that same rule again does not trigger a modeset, even after the internal panel
is off.

On startup, hotplug, or config reload with the Dell connected, disable `eDP-1`
and reset the Dell rule to `preferred`. If it is still connected but not at 4K60
after 1.5 seconds, request a DisplayPort link retrain and switch to the explicit
`3840x2160@60` rule. The change from `preferred` to an explicit mode forces a
new modeset. Skip the retry if the Dell is already at 4K60 or was unplugged.

The root-owned `/usr/local/sbin/dp-link-retrain` helper uses passwordless wheel
sudo and the i915 `i915_dp_force_link_retrain` debugfs entry. Both laptop models
use i915 (Dell XPS 13 9350 Skylake, ThinkPad T14 Gen2 Intel Tiger Lake). Without
that entry, the helper has no effect, but Hyprland still retries the modeset.

Re-enabling the internal panel after unplug rebuilds its `desc:` rule. A bare
`{ output = "eDP-1", disabled = false }` rule uses the defaults (preferred
mode, automatic scale) and would shadow the per-panel scale, because the last
matching rule wins.

## Mako notification lifetime

Mako notifications remain visible until the user left-clicks them. The shared
Mako configuration ignores expiry timeouts requested by applications.

## Hyprlock widget placement

Use output-relative percentage positions for Hyprlock widgets that are placed
beside one another. The keyboard-layout label is centered 6% to the right of
the screen center, alongside the centered 15%-wide password field.

Hyprlock does not apply Hyprland monitor scale to label fonts. The layout
indicator has a font-size specific to each supported output: `42` on the Dell
S2722QC at scale `1.67`, and `25` on the eDP-1 laptop panel at scale `1`.

## Wallpaper changer backend

The wallpaper changer uses hyprpaper when a running Hyprland instance is
available. It sets hyprpaper's fallback wallpaper, which covers outputs without
a monitor-specific wallpaper. In other sessions, it uses the configured
GSettings schema.

Hyprpaper splash text is disabled in the managed `hyprpaper.conf`.

## Screenshots

`SUPER + \` or `Print` opens Hyprsnap. Select a region, then choose copy,
save, or another action from its menu. Save writes to `~/Pictures/Screenshots`.
`SUPER + ALT + \` or `ALT + Print` uses the vendored Grimblast to copy and
save the active window.

On Ubuntu, the role installs Hyprsnap dependencies and a private compatibility
shim for ImageMagick 6. The launcher uses it only when `magick` is unavailable.
On Arch Linux, the AUR package provides Hyprsnap and its dependencies; the
launcher uses the native `magick` without the Ubuntu shim.

## Default wallpaper

Disable Hyprland's default wallpaper (`misc:force_default_wallpaper = 0`).
It draws anime mascot with random quote text on desktop. Use hyprpaper instead.
Also set `misc:disable_splash_rendering = true` to kill small random quote text
when no wallpaper layer covers background. Hyprpaper splash stays off in
managed `hyprpaper.conf`.

## SOF HDMI/DisplayPort audio on Ubuntu

Install `alsa-ucm-conf` and `alsa-topology-conf` on Ubuntu so PipeWire and
WirePlumber load the ALSA Use Case Manager (`HiFi`) profile for Intel SOF
(`sof-hda-dsp`) controllers and expose HDMI/DisplayPort audio sinks.

## Backlight control on Ubuntu

The `XF86MonBrightnessUp` and `XF86MonBrightnessDown` bindings call
`brightnessctl`. Arch builds it with logind support and sets brightness through
`org.freedesktop.login1.Session.SetBrightness`, so no group membership or
writable sysfs file is needed (Dell XPS 13). Ubuntu's build lacks that support
and writes `/sys/class/backlight/*/brightness` directly; its
`90-brightnessctl.rules` grants write access to group `video` instead.

The `laptop_utilities` role adds the current user to `video` on Ubuntu only.
Without it the bindings fail with `Permission denied`. Group membership takes
effect after re-login.

## Foot URL detection

`osc8-underline=always` in `[url]` keeps OSC-8 hyperlinks underlined outside
URL mode, so they are visible before `Control+Shift+o`. Plain-text URLs are
detected by foot's default regex; a link rendered only as display text with a
hidden URL cannot be detected by any foot setting. Terminal-facing agents must
print bare URLs instead of `[label](url)` Markdown links.
