// Admin page (Sveltia CMS). Lets the owner add / edit / hide pieces from a form.
// Saving commits a JSON file to content/pieces/ and a photo to public/catalog/
// in the GitHub repo; the host then rebuilds the site. The catalog validator in
// build/catalog.js still checks every piece, so a bad entry can't go live.
import { init } from '@sveltia/cms';
import collections from '../content/collections.json';

const REPO = 'Dyia-Alqaisi/kunooz-alsharq-portfolio';
// Set once the GitHub login helper is deployed on Cloudflare Workers.
// Until then: "Sign in with token" (GitHub) or "Work with Local Repository".
const AUTH_URL = '';

const bilingual = (name, label, hint, required = true) => ({
  name, label, hint, required, widget: 'object', collapsed: false,
  fields: [
    { name: 'ar', label: 'بالعربي', widget: 'string' },
    { name: 'en', label: 'English', widget: 'string' },
  ],
});

// One admin section per jewellery collection: "الخواتم" → new piece lands in rings.
const sections = collections.map((c) => ({
  name: c.slug,
  label: c.name.ar,
  label_singular: 'قطعة',
  description: c.name.en,
  folder: 'content/pieces',
  format: 'json',
  extension: 'json',
  filter: { field: 'collection', value: c.slug },
  create: true,
  delete: true,
  slug: `${c.slug}-{{uuid_short}}`,
  identifier_field: 'name.ar',
  summary: '{{name.ar}}',
  sortable_fields: ['order', 'name.ar'],
  editor: { preview: false },
  fields: [
    { name: 'collection', widget: 'hidden', default: c.slug },
    bilingual('name', 'اسم القطعة', 'مثال: خاتم سوليتير / Solitaire ring'),
    { name: 'images', label: 'الصور', widget: 'image', multiple: true, min: 1, max: 10,
      hint: 'من 1 إلى 10 صور حقيقية. الصورة الأولى هي الصورة الرئيسية. تُصغَّر تلقائياً عند الرفع.' },
    { name: 'karat', label: 'العيار', widget: 'select', required: false,
      options: ['9', '10', '14', '18', '21', '22', '24'] },
    { name: 'weight', label: 'الوزن (غرام)', widget: 'string', required: false,
      pattern: [String.raw`^\d{1,4}(\.\d{1,2})?$`, 'رقم فقط، مثال 3.25'] },
    bilingual('alt', 'وصف الصورة (اختياري)', 'لمن لا يرى الصورة، مثال: خاتم ذهب عيار 18 بفص ألماس', false),
    { name: 'order', label: 'الترتيب', widget: 'number', value_type: 'int', required: false,
      hint: 'رقم أصغر = يظهر أولاً' },
    { name: 'sold', label: 'إخفاء القطعة (بيعت)', widget: 'boolean', default: false, required: false },
  ],
}));

// Home page: one cover photo per collection card. Names and taglines are editable;
// collections can't be added or removed here (each one also needs its own page).
const home = {
  name: 'home',
  label: 'الصفحة الرئيسية',
  description: 'Home page collection cards',
  files: [{
    name: 'covers',
    label: 'أغلفة المجموعات',
    file: 'content/collections.json',
    format: 'json',
    editor: { preview: false },
    fields: [{
      name: 'collections', label: 'المجموعات', widget: 'list', root: true,
      allow_add: false, allow_remove: false, allow_reorder: false, collapsed: true,
      summary: '{{name.ar}}', thumbnail: 'cover',
      fields: [
        { name: 'slug', widget: 'hidden' },
        { name: 'order', widget: 'hidden' },
        bilingual('name', 'اسم المجموعة', ''),
        bilingual('tagline', 'الوصف القصير', ''),
        { name: 'cover', label: 'صورة الغلاف', widget: 'image', required: false,
          hint: 'إذا تُركت فارغة، تظهر الصورة الرئيسية لأول قطعة في المجموعة.' },
      ],
    }],
  }],
};

init({
  config: {
    load_config_file: false,
    backend: { name: 'github', repo: REPO, branch: 'main', ...(AUTH_URL && { base_url: AUTH_URL }) },
    publish_mode: 'editorial_workflow',
    media_folder: 'public/catalog',
    public_folder: '/catalog',
    media_libraries: {
      default: {
        config: {
          max_file_size: 25 * 1024 * 1024,
          slugify_filename: true,
          filename_template: '{{year}}{{month}}{{day}}-{{uuid_short}}',
          transformations: { raster_image: { format: 'webp', quality: 82, width: 2000, height: 2000 } },
        },
      },
    },
    collections: [home, ...sections],
  },
});
