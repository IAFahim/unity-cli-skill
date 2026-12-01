# Releases

Tl (IAFahim/tl) publishes to NuGet automatically: pushing a `v*` tag runs `publish-nuget.yml` (release gate, artifact verification, then OIDC trusted-publishing push in dependency order with `--skip-duplicate`); never push packages by hand, and re-run an existing tag with `gh workflow run publish-nuget.yml -f tag=<tag>`.

tl pins .NET SDK 10.0.401 in `global.json`: where the default `dotnet` is newer (mise 11), run its local release gates with `DOTNET_ROOT=$HOME/.dotnet PATH=$HOME/.dotnet:$PATH`. NuGet lists accepted packages one by one and can take more than 30 minutes; wait for all four before publishing the release page (verified 2026-12-01).
