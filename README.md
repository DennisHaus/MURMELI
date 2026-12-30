# MURMELI

**Rhino Grasshopper plug-in for working with Swiss geodata in landscape architecture and architecture.**
From swisstopo LiDAR to 3D-printed formworks, sand models and back to digital analysis.

**Website:** https://dennishaus.github.io/MURMELI/
**Food4Rhino:** https://www.food4rhino.com/en/app/murmeli
**Paper:** [Hybrid Terrain Modeling (JoDLA 2026)](https://dennishaus.github.io/overview/hub.html?kind=writing&read=hybrid-terrain-modeling) · doi:[10.14627/537770039](https://doi.org/10.14627/537770039)
**Video:** https://youtu.be/fldxn9C9Zao

Current version: v1.0 beta (10 December 2026, Rhino 8, 81 components, in [`v1.0-beta/`](v1.0-beta)). For Rhino 7: v0.8 (14 April 2026). MIT license, free.

![MURMELI 1.0 toolbar](assets/figures/murmeli-1.0-toolbar.png)

---

## Download

| What | File |
|---|---|
| **Installer 1.0 beta** (Rhino 8, all 81 components in one file) | [`v1.0-beta/MURMELI_1.0_beta_Installer.ghuser`](https://github.com/DennisHaus/MURMELI/raw/main/v1.0-beta/MURMELI_1.0_beta_Installer.ghuser) |
| **Panel 1.0 beta** (Rhino 8, the tools without Grasshopper) | [`v1.0-beta/MURMELI_1.0_beta_Panel.yak`](https://github.com/DennisHaus/MURMELI/raw/main/v1.0-beta/MURMELI_1.0_beta_Panel.yak) |
| Documentation 1.0 beta (PDF, 15 pages) | [`v1.0-beta/MURMELI_1.0_beta_Documentation.pdf`](v1.0-beta/MURMELI_1.0_beta_Documentation.pdf) |
| All 1.0 files (user objects, icons, source) | [`v1.0-beta/`](v1.0-beta) |
| Installer 0.8 (Rhino 7 and 8) | [`Installer_Murmeli_v0.8.ghuser`](https://github.com/DennisHaus/MURMELI/raw/main/Installer_Murmeli_v0.8.ghuser) |
| Documentation 0.8 (PDF) | [`250818_Documentation.pdf`](250818_Documentation.pdf) |
| Python components 0.8 (.ghpy) | [`ComponentLibraries/`](ComponentLibraries) |
| User objects 0.8 (.ghuser) | [`UserObjects/`](UserObjects) |
| Everything as ZIP | [main.zip](https://github.com/DennisHaus/MURMELI/archive/refs/heads/main.zip) |

## Install

**1.0 beta (Rhino 8)**
1. Drag `MURMELI_1.0_beta_Installer.ghuser` onto the Grasshopper canvas.
2. Connect a Boolean Toggle to `install` and set it to True.
3. Restart Rhino. The components appear in the tab MURMELI.

**1.0 beta as a Rhino panel, without Grasshopper (Rhino 8)**
1. Drag `MURMELI_1.0_beta_Panel.yak` onto the Rhino window.
2. Restart Rhino and type `Murmeli`. The panel docks at the side with 76 tools.

Installer and panel work independently; install one or both.

**0.8 with the installer (Rhino 7)**
1. Download `Installer_Murmeli_v0.8.ghuser`.
2. Drag and drop it into Grasshopper.
3. Set “Installation” and “Overwrite” to True.
4. Restart Rhino.

**0.8 by hand**
1. In Grasshopper, open *File › Special Folders › Components Folder* and copy the `.ghpy` files from `ComponentLibraries/` there.
2. Open *File › Special Folders › User Object Folder* and copy the `.ghuser` files from `UserObjects/` there.
3. Restart Rhino.

Rhino 8 uses the IronPython plug-in. Reading `.laz` files needs Rhino 8 and the `lasrz`, `laszip` and `laspy` packages.

## MURMELI 1.0 beta

Version 1.0 rebuilds the plug-in as 79 Python 3 components for
Rhino 8 in eight panels: 0 Installer, 1 Import, 2 Tools,
3a Spatial Analysis, 3b Temporal Analysis, 4a Spatial Design,
4b Temporal Design, 5 Export. Drag the installer onto the Grasshopper
canvas, set `install` to True and restart Rhino. Version 0.8
keeps its own tab; `remove_old` moves its files into a backup
folder. All components, the documentation, both icon sets and
the source code are in [`v1.0-beta/`](v1.0-beta), described in
[`v1.0-beta/README.md`](v1.0-beta/README.md).

## Components (0.8)

| Tab | Component | File | Notes |
|---|---|---|---|
| 1 Import | SwissBuildings3D (.dxf) | `ComponentLibraries/…ImportDXF….ghpy` · `UserObjects/Vector Import DXF Rhino8_2.ghuser` | Rhino 7 / Rhino 8 |
| 1 Import | SwissAlti3D (.xyz) | `ComponentLibraries/…ImportXYZ….ghpy` | |
| 1 Import | SwissSurface3D 2018–2024 (.las) | `UserObjects/Point Import LAS color.ghuser` | |
| 1 Import | SwissSurface3D 2025– (.laz) | `UserObjects/Point Import LAZ color.ghuser` | Rhino 8 |
| 2 Tools | Advanced Mesh Clipper | `UserObjects/Advanced Mesh Clipper.ghuser` | |
| 2 Tools | Advanced Mesh Flipper | `ComponentLibraries/…FaceDown….ghpy` | |
| 2 Tools | Point Combiner | `ComponentLibraries/…CombinePts….ghpy` | |
| 2 Tools | Point Thinner | `ComponentLibraries/…PointThinner….ghpy` | |
| 2 Tools | Point z-Value Max / Min | `UserObjects/Point z-Value Max_1.ghuser` · `Point z-Value Min._1.ghuser` | |
| 2 Tools | Shift to Zero / Shift Z to Zero | `UserObjects/Shift to Zero.ghuser` · `Shift Z to Zero.ghuser` | |
| 2 Tools | Switch Mesh > df / > Brep | `UserObjects/Switch Mesh→DF_1.ghuser` · `Switch Mesh to Brep.ghuser` | |
| 3 Analysis | Contour Lines Simple / Refined | `ComponentLibraries/…SimpleContours….ghpy` · `…RefinedContours….ghpy` | |
| 3 Analysis | Section / Section Series | `UserObjects/Section_1.ghuser` · `Section Series.ghuser` | |
| 3 Analysis | Slope Analysis | `UserObjects/Slope Analysis_1.ghuser` | Rhino 8 |
| 3 Analysis | Water Flow Lines | `UserObjects/Flow Lines.ghuser` · `Water Accumulation_1.ghuser` | Rhino 8 |
| 3 Analysis | Watershed | `UserObjects/Watershed Basins (TIN).ghuser` | Rhino 8 |
| 3 Analysis | Volume Cut & Fill | `UserObjects/Volume Cut and Fill_1.ghuser` | Rhino 8 |
| 4 Export | 3D Print Files (.stl) | `UserObjects/Export STL Rhino 7.ghuser` · `Export STL Rhino 8_1.ghuser` | |

Descriptions of every component, with single-file downloads, are on the [website](https://dennishaus.github.io/MURMELI/#plugin).

## Repository layout

```
index.html                   Website (GitHub Pages)
style.css                    Website styles
app.js                       Website script
content.js                   All website text, components and file links
assets/figures/              Figures from the paper
assets/icons-1.0/            Icons of the 1.0 components (website)
v1.0-beta/                   MURMELI 1.0 beta: installer, documentation,
                             user objects, icons, source
ComponentLibraries/          Python components (.ghpy)
UserObjects/                 Grasshopper user objects (.ghuser)
Installer_Murmeli_v0.8.ghuser
250818_Documentation.pdf
LICENSE
```

To publish the website: **Settings › Pages › Deploy from a branch › `main` / `/ (root)`**.

When files are added or renamed, update the `files` entries in `content.js`
so the website's download links keep pointing to them.

## Cite

Häusler, D., Vollmer, M., Voser, M., Fricker, P. (2026). Hybrid Terrain Modeling: A Multidimensional Landscape Design Method. *Journal of Digital Landscape Architecture* 11, 403–410. https://doi.org/10.14627/537770039

## Credits

Developed at the Chair of Landscape Architecture of Martina Voser and the LVML, Institute for Landscape and Urban Studies, ETH Zürich.

- Version 1.0: Dennis Häusler
- Up to version 0.9: Dennis Häusler, Nathan Loretan and Matthias Vollmer

Claude (Anthropic) and ChatGPT (OpenAI) were used for coding.

Based on the ideas of:

- [Docofossor](https://github.com/dbt-ethz/docofossor) by Mathias Bernhard and Ilmar Hurkxkens (Digital Building Technologies and Chair of Landscape Architecture of Christophe Girot, ETH Zürich, MIT license): the relative and absolute terrain operations 41 to 46 follow its 'form' and 'level', and Mesh to df writes its distance field.
- [Landform Brush](https://zihaozhang.cc/tools/landform-brush/) by Zihao Zhang (City College of New York): shaping terrain by hand in the Rhino viewport, the inspiration for Earthworks (81). MURMELI uses its own code.

Before using public open government data, check the [swisstopo terms of use](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices).

## License

Plug-in and website code: [MIT](LICENSE), copyright ETH Zurich. Figures in `assets/figures/`: Häusler et al. (2026), CC BY-ND 4.0, credits per figure in [`assets/figures/README.md`](assets/figures/README.md).
