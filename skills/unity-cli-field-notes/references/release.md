# Releases

Tl (IAFahim/tl) publishes to NuGet automatically: pushing a `v*` tag runs `publish-nuget.yml` (release gate, artifact verification, then OIDC trusted-publishing push in dependency order with `--skip-duplicate`); never push packages by hand, and re-run an existing tag with `gh workflow run publish-nuget.yml -f tag=<tag>`.

When a release adds a package with a new name, put its `dotnet nuget push` line first. If nuget.org refuses the new name, the step stops before any other package of that version is out (the trusted publishing policy has its own scope for new packages and a name pattern). Tl 5.0.0 did this with `Tl.Params`; a later pull request appended the next new name at the end and lost it, so check the order before each tag.

tl pins .NET SDK 10.0.401 in `global.json`: where the default `dotnet` is newer (mise 11), run its local release gates with `DOTNET_ROOT=$HOME/.dotnet PATH=$HOME/.dotnet:$PATH`. NuGet lists accepted packages one by one and can take more than 30 minutes; wait for all four before publishing the release page (verified 2026-12-01).
