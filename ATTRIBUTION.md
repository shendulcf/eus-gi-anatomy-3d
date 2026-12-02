# BodyParts3D upper abdomen reference

BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International.

- [BodyParts3D license](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [human-atlas upstream attribution and mesh processing](https://github.com/ashemag/human-atlas/blob/1c38bf35c254a891200d3cedecfd57abebe83d8d/public/ATTRIBUTION.md)

The reference viewer contains a subset of 33 upper abdominal meshes from BodyParts3D 4.0 via human-atlas. Meshes were converted to millimetres and rounded to 0.01 mm. Chinese labels and display colours were added. The Blender and glTF exports convert those meshes to metres, add materials and retain the FMA and BodyParts3D identifiers. Blender uses Z up and glTF uses Y up.

The liver uses the eight parenchymal elements FJ2816 and FJ2818–FJ2824. The distal esophagus is a display crop of FJ2563, retaining the inferior 70 mm along the superior–inferior axis. The proximal clip is left open. Segment identifiers are preserved.

For the teaching atlas, 52 vertices of the superior mesenteric vein (FJ3647) were shifted anteriorly by up to 7 mm at the crossing of the horizontal duodenum (FJ2573), with a smooth taper to the original mesh at both ends. This local correction removes a surface intersection in the source meshes. It is an illustrative edit, not a measurement from imaging.

A subsequent intersection review adapted local portions of the superior mesenteric artery (both source meshes), distal superior mesenteric vein, inferior vena cava, splenic vein, stomach, duodenum and both kidneys. Corrections taper into the surrounding source geometry. The affected arterial and caval meshes were subdivided across the bends before repositioning. The edits preserve the original structure identifiers. These teaching edits were checked against the displayed surfaces without registering them to patient imaging.
