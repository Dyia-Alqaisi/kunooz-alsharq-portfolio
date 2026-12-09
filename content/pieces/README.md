# Pieces

Easiest way: the admin page at `/admin/` (form with photo upload; photos are
converted to WebP, max 2000 px). Pieces made there have no `id` field: the file
name is the id, and the image path starts with `/catalog/`. Both are accepted.

One JSON file per piece. File name = piece id (e.g. `ring-001.json`).
Images go in `public/catalog/` (2400 px, 600–800 KB). Only real shop photos.

```json
{
  "id": "ring-001",
  "collection": "rings",
  "name": { "ar": "خاتم سوليتير", "en": "Solitaire ring" },
  "karat": "18",
  "weight": "3.2",
  "images": ["catalog/ring-001.jpg", "catalog/ring-001-side.jpg"],
  "alt": { "ar": "خاتم ذهب عيار 18 بفص ألماس", "en": "18k gold ring with a diamond" },
  "sold": false,
  "order": 1
}
```

- `collection` must match a `slug` in `content/collections.json`.
- `images`: 1–10 photos, the first is the main photo (a single `"image"` also works).
- `karat`, `weight`, `alt`, `order` are optional. `sold: true` hides the piece.
- The build fails if a file is invalid, so a bad entry never reaches the live site.
