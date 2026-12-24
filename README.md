# Wardale 5AT for Derail Valley

The complete source of the Wardale 5AT, an oil-fired 4-6-0 for Derail Valley, made by JimTaplin with [Custom Car Loader](https://github.com/derail-valley-modding/custom-car-loader). It is based on David Wardale's 5AT design, which was never built.

**Just want to drive it?** Download the mod from [Nexus Mods](https://www.nexusmods.com/derailvalley/mods/1770) or from [Releases](https://github.com/james-taplin/wardale-5at/releases). You do not need this repository.

![The locomotive in 1.3](development-1.3/evidence/after/whole_locomotive.jpg)

## What is here

| Folder | Contents |
|---|---|
| [`development-1.3`](development-1.3) | Source of version 1.3.0, the current release |
| [`source-release-1.2/Wardale 5AT Source 1.2`](source-release-1.2/Wardale%205AT%20Source%201.2) | Source of the older 1.2 release |
| `companions` | Two small separate mods: optional brakes and a diagnostic tool |
| `unity_src`, `blender`, `tools`, `runtime`, `docs`, `audio_work` | Earlier scripts and notes, kept as history. Many point to folders on the author's own computer and will not run as they are |

## Building it

You need Unity **2019.4.40f1**, a .NET SDK and your own copy of Derail Valley with Unity Mod Manager, Custom Car Loader and Custom Licenses. Blender is only needed to change shapes.

1. Clone the repository with [Git LFS](https://git-lfs.com) installed. Two shading maps are too big for ordinary Git; everything else is.
2. Read [`development-1.3/START HERE.md`](development-1.3/START%20HERE.md). It says which file to open for each part, and gives the build command.

On Windows, clone into a short folder such as `C:\5AT` and run `git config --global core.longpaths true` first, because some paths are long.

## Licence

The 5AT's own code, models, textures and sounds are released into the public domain under [The Unlicense](LICENSE). Use, change and share them however you like; you do not need to ask.

A few parts belong to others and keep their own licences:

- Custom Car Loader's creation kit in `UnityProject/Assets/CarCreator` (MIT) and JSONObject (MIT): see `development-1.3/ThirdParty`
- The shaders adapted from Unity's built-in ones: see `development-1.3/ModData/SHADER_NOTICES.txt`

No Derail Valley files are included. This is a fan-made mod and is not connected with the makers of the game.
