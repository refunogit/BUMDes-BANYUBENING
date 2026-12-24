#!/usr/bin/env python3
"""QC v3.3.3: balance + route + fitur wajib."""
import pathlib, re, subprocess, sys

errors = []
files = subprocess.run(['git','diff','--name-only'],capture_output=True,text=True).stdout.split()
files += subprocess.run(['git','ls-files','--others','--exclude-standard'],capture_output=True,text=True).stdout.split()

for f in files:
    p = pathlib.Path(f)
    if not p.exists() or p.suffix != '.php': continue
    src = p.read_text()
    if 'views/' in str(p):
        for d in ['if','foreach','forelse','unless','for']:
            o=len(re.findall(r'@'+d+r'\b',src)); c=len(re.findall(r'@end'+d+r'\b',src))
            if o!=c: errors.append(f"{p}: @{d} {o} vs @end{d} {c}")
        o=len(re.findall(r'@php\b(?!\()',src)); c=len(re.findall(r'@endphp',src))
        if o!=c: errors.append(f"{p}: @php {o} vs @endphp {c}")
    else:
        PAIR={'}':'{',')':'(',']':'['}; opens={'{':0,'(':0,'[':0}
        i=0; ctx=None; s=src
        while i < len(s):
            c=s[i]
            if ctx is None and s.startswith('/*',i): ctx='block'; i+=2; continue
            if ctx is None and s.startswith('//',i): ctx='line'; i+=2; continue
            if ctx is None:
                if c in ('"',"'",'`'): ctx=c; i+=1; continue
                if c in opens: opens[c]+=1
                elif c in PAIR: opens[PAIR[c]]-=1
                i+=1
            else:
                if ctx=='line' and c=='\n': ctx=None
                elif ctx=='block' and s.startswith('*/',i): ctx=None; i+=2; continue
                elif c=='\\': i+=2; continue
                elif ctx in ('"',"'",'`') and c==ctx: ctx=None
                i+=1
        for k,v in opens.items():
            if v!=0: errors.append(f"{p}: {k} {v}")

# JS balance
src = pathlib.Path('resources/js/app.js').read_text()
PAIR={'}':'{',')':'(',']':'['}; opens={'{':0,'(':0,'[':0}
i=0; ctx=None
while i < len(src):
    c=src[i]
    if ctx is None and src.startswith('//',i): ctx='line'; i+=2; continue
    if ctx is None and src.startswith('/*',i): ctx='block'; i+=2; continue
    if ctx is None:
        if c in ('"',"'",'`'): ctx=c; i+=1; continue
        if c in opens: opens[c]+=1
        elif c in PAIR: opens[PAIR[c]]-=1
        i+=1
else_: None
def scan(s, skip_line=True):
    PAIR={'}':'{',')':'(',']':'['}; opens={'{':0,'(':0,'[':0}
    i=0; ctx=None
    while i < len(s):
        c=s[i]
        if ctx is None and s.startswith('//',i): ctx='line'; i+=2; continue
        if ctx is None and s.startswith('/*',i): ctx='block'; i+=2; continue
        if ctx is None:
            if c in ('"',"'",'`'): ctx=c; i+=1; continue
            if c in opens: opens[c]+=1
            elif c in PAIR: opens[PAIR[c]]-=1
            i+=1
        else:
            if ctx=='line' and c=='\n': ctx=None
            elif ctx=='block' and s.startswith('*/',i): ctx=None; i+=2; continue
            elif c=='\\': i+=2; continue
            elif ctx in ('"',"'",'`') and c==ctx: ctx=None
            i+=1
    return opens
for k,v in scan(src).items():
    if v!=0: errors.append(f'app.js: {k} {v}')

# Route names di blade
KNOWN = {'home','about','units.index','units.show','products.index','products.show','posts.index','posts.show',
 'gallery.index','gallery.show','statistics.index','documents.index','contact','contact.store','services.index',
 'complaints.create','complaints.store','complaints.track','sitemap','login','login.attempt','logout','login.legacy',
 'admin.profile','admin.profile.update','admin.dashboard','admin.legacy','admin.legacy.any',
 'electricity.check','electricity.submit','documents.download','infographic.download',
 'admin.posts.index','admin.posts.store','admin.posts.create','admin.posts.edit','admin.posts.update','admin.posts.destroy','admin.posts.publish',
 'admin.unit-categories.index','admin.unit-categories.store','admin.unit-categories.update','admin.unit-categories.destroy',
 'admin.units.index','admin.units.store','admin.units.create','admin.units.edit','admin.units.update','admin.units.destroy',
 'admin.products.index','admin.products.store','admin.products.create','admin.products.edit','admin.products.update','admin.products.destroy',
 'admin.gallery.index','admin.gallery.store','admin.gallery.create','admin.gallery.edit','admin.gallery.update','admin.gallery.destroy','admin.gallery.edit-photos','admin.gallery.photos.store','admin.gallery.photos.update','admin.gallery.photos.destroy',
 'admin.staff.index','admin.staff.store','admin.staff.create','admin.staff.edit','admin.staff.update','admin.staff.destroy',
 'admin.documents.index','admin.documents.store','admin.documents.create','admin.documents.edit','admin.documents.update','admin.documents.destroy',
 'admin.faqs.index','admin.faqs.store','admin.faqs.update','admin.faqs.destroy',
 'admin.village-statistics.index','admin.village-statistics.store','admin.village-statistics.update','admin.village-statistics.destroy',
 'admin.digital-services.index','admin.digital-services.store','admin.digital-services.update','admin.digital-services.destroy',
 'admin.electricity-customers.index','admin.electricity-customers.store','admin.electricity-customers.update','admin.electricity-customers.destroy',
 'admin.electricity-bills.index','admin.electricity-bills.store','admin.electricity-bills.update','admin.electricity-bills.destroy','admin.electricity-bills.reset-form','admin.electricity-bills.reset',
 'admin.finance.index','admin.finance.store','admin.finance.update','admin.finance.destroy','admin.finance.download',
 'admin.finance-notes.store','admin.finance-notes.update','admin.finance-notes.destroy',
 'admin.complaints.index','admin.complaints.show','admin.complaints.update','admin.complaints.destroy',
 'admin.statistics.index','admin.statistics.store','admin.statistics.create','admin.statistics.edit','admin.statistics.update','admin.statistics.destroy','admin.statistics.show','admin.statistics.submit','admin.statistics.approve','admin.statistics.reject',
 'admin.users.index','admin.users.store','admin.users.create','admin.users.edit','admin.users.update','admin.users.destroy',
 'admin.settings.index','admin.settings.update','admin.messages.index','admin.messages.show','admin.messages.update','admin.messages.destroy','admin.audit-logs.index'}
for f in pathlib.Path('resources/views').rglob('*.blade.php'):
    for m in re.finditer(r"route\('([a-zA-Z0-9\-.]+)'", f.read_text()):
        if m.group(1) not in KNOWN:
            errors.append(f"{f}: route '{m.group(1)}' tidak dikenal")

must = {
    'app/Support/HtmlSanitizer.php': ['ALLOWED_STYLES', '<font\\b', 'font-size'],
    'app/Http/Controllers/PublicStatistic/StatisticController.php': ['infographic_download_enabled', 'downloadPdf', 'abort_unless'],
    'resources/views/statistics/print.blade.php': ['INFOGRAFIS LAPORAN KEUANGAN', 'window.print'],
    'resources/views/admin/components/wysiwyg.blade.php': ['exec(', 'x-ref="editor"', 'x-ref="source"', 'HtmlSanitizer::clean'],
    'resources/views/partials/digital-services.blade.php': ['infographic_download_enabled'],
}
for f, keys in must.items():
    src = pathlib.Path(f).read_text()
    for k in keys:
        if k not in src: errors.append(f'{f}: hilang "{k}"')

# seeder data katalog harus hilang
if pathlib.Path('database/seeders/DigitalServiceSeeder.php').exists():
    errors.append('DigitalServiceSeeder masih ada!')
dbseed = pathlib.Path('database/seeders/DatabaseSeeder.php').read_text()
if 'DigitalServiceSeeder' in dbseed: errors.append('DatabaseSeeder masih memanggil DigitalServiceSeeder')
if 'infographic_download_enabled' not in pathlib.Path('database/seeders/SettingsSeeder.php').read_text():
    errors.append('SettingsSeeder: toggle unduh hilang')

# sanitasi 6 controller
for c in ['UnitController','ProductController','GalleryAlbumController','StaffController','FaqController','DigitalServiceController']:
    s = pathlib.Path(f'app/Http/Controllers/Admin/{c}.php').read_text()
    if 'HtmlSanitizer::clean' not in s: errors.append(f'{c}: tidak menyanitasi')

print('\n'.join(errors) if errors else 'QC v3.3.3: OK semua')
sys.exit(1 if errors else 0)
