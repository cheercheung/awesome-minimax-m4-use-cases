"""Check the checked-in catalog independently of the renderer."""
from collections import Counter
from datetime import date
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r'\]\(([^\s)]+)\)')
HTML_LINK = re.compile(r'\b(?:href|src)="([^"]+)"')
ANCHOR = re.compile(r'\bid="([\w-]+)"')
POST = re.compile(r'https://x\.com/([A-Za-z0-9_]+)/status/[0-9]{15,22}$')
HN_ITEM = re.compile(r'https://news\.ycombinator\.com/item\?id=\d+$')
SAFE_ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*$')
PRIVATE_SOURCE = re.compile(r'/Users/|slack\.com/archives|slack-files\.com|X-Amz-Signature=', re.I)
SUPPORT_FILES = (
    'LICENSE','CONTRIBUTING.md','CODE_OF_CONDUCT.md','SECURITY.md','docs/evidence.md',
    '.github/ISSUE_TEMPLATE/case.yml','.github/PULL_REQUEST_TEMPLATE.md','.github/workflows/audit.yml',
)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_text(path):
    return path.read_text(encoding='utf-8')


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def links(markdown):
    return {unescape(ref) for ref in MARKDOWN_LINK.findall(markdown)+HTML_LINK.findall(markdown)}


def edition(locale):
    return 'README.md' if locale=='en' else f'README_{locale}.md'


def detail_path(locale, item):
    folder='' if locale=='en' else locale+'/'
    return f'cases/{folder}{item["id"]}.md'


class Gallery(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.tables = []
        self.anchors = []
        self.images = []
        self.table = None
        self.cell = None
        self.row = None
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attributes=dict(attrs)
        if 'id' in attributes:
            self.anchors.append(attributes['id'])
        if tag=='table':
            require(self.table is None,'Nested gallery table')
            self.table=[]
            self.tables.append(self.table)
        elif tag=='tr':
            require(self.table is not None and self.row is None,'Invalid table row')
            self.row=[]
            self.table.append(self.row)
        elif tag=='td':
            require(self.row is not None and self.cell is None,'Invalid gallery cell')
            self.cell={'ids':[],'images':[],'links':[]}
            self.row.append(self.cell)
        elif tag=='a':
            if self.cell is not None and attributes.get('href'):
                self.cell['links'].append(attributes['href'])
            if self.cell is not None and attributes.get('id'):
                self.cell['ids'].append(attributes['id'])
        elif tag=='img':
            require(bool(attributes.get('alt')) and bool(attributes.get('src')),'Image without alt text or source')
            self.images.append(attributes['src'])
            if self.cell is not None:
                self.cell['images'].append(attributes['src'])

    def handle_endtag(self, tag):
        if tag=='table':
            self.table=None
        elif tag=='tr':
            self.row=None
        elif tag=='td':
            self.cell=None


def check_creator_link(source, author_url, platform):
    if platform=='Web':
        article=urlsplit(source)
        publisher=urlsplit(author_url)
        require(article.scheme==publisher.scheme=='https' and article.hostname
                and article.netloc==publisher.netloc and article.username is None
                and article.path not in ('','/') and article.path!=publisher.path,
                f'Invalid first-party publication attribution for {source}')
        return
    if platform=='HN':
        parsed=urlsplit(author_url)
        require(HN_ITEM.fullmatch(source) and parsed.scheme=='https'
                and parsed.netloc=='news.ycombinator.com' and parsed.path=='/user'
                and parsed.query.startswith('id='),f'Invalid Hacker News attribution for {source}')
        return
    post=POST.fullmatch(source)
    require(platform=='X' and post and author_url.lower()==f'https://x.com/{post[1]}'.lower(),
            f'Invalid creator attribution for {source}')


def check_inventory(data):
    rows=data['cases']
    categories=data['categories']
    require([row['number'] for row in rows]==list(range(1,len(rows)+1)),'Noncontiguous numbering')
    require(len(rows)==len({row['id'] for row in rows})==len({row['output_url'] for row in rows}),'Case or artifact duplication')
    require(list(dict.fromkeys(row['category'] for row in rows))==categories,'Category count or order differs from inventory')
    require(len(data['locales'])==len(set(data['locales'])) and data['locales'][0]=='en','Invalid edition list')
    require(date.fromisoformat(data['checked_on']).isoformat()==data['checked_on'],'Invalid snapshot date')
    for row in rows:
        require(SAFE_ID.fullmatch(row['id']),f'Invalid case id in {row}')
        require(bool(row['title'] and row['takeaway'] and row['author']),f'Incomplete case {row["id"]}')
        require(date.fromisoformat(row['date'])<=date.fromisoformat(data['checked_on']),f'Unexpected date in {row["id"]}')
        require(all(urlsplit(row[x]).scheme=='https' for x in ('source_url','output_url','author_url')),f'Insecure URL in {row["id"]}')
        if row['origin']=='official':
            require(row['source_url']==data['official_release'] and row['author']=='MiniMax',f'Unexpected release attribution in {row["id"]}')
            require(row['output_url']==row.get('source_video') or urlsplit(row['output_url']).hostname.endswith('.space.mcode.cn'),f'Media does not lead to official artifact in {row["id"]}')
        else:
            require(row['origin'] in ('early-access','community') and row['output_url']==row['source_url'],f'Unexpected case provenance in {row["id"]}')
            check_creator_link(row['source_url'],row['author_url'],row.get('source_platform','X'))
        related=row.get('related_sources',[])
        evidence_urls={item['source_url'] for item in related}
        require(len(evidence_urls)==len(related) and row['source_url'] not in evidence_urls,f'Duplicate evidence in {row["id"]}')
        for item in related:
            check_creator_link(item['source_url'],item['author_url'],item['platform'])
        path=ROOT/row['preview']
        require(path.is_file() and path.parent==ROOT/'assets' and path.stem==row['id'] and file_hash(path)==row['preview_sha256'],f'Preview content mismatch for {row["id"]}')
        kind=row.get('preview_kind')
        if kind=='source-card':
            platform=row.get('source_platform')
            attributed=platform=='HN' or (platform=='X' and row.get('preview_label')=='Author-reported limitation')
            require(attributed and not row.get('source_video') and not row.get('source_thumbnail'),
                    f'Invalid editorial preview in {row["id"]}')
        if kind=='browser-demo':
            pages=row.get('demo_pages',[])
            preview_source=row.get('preview_source_url')
            require(row.get('source_platform')=='HN' and preview_source in pages
                    and len(set(pages))==len(pages) and all(urlsplit(page).scheme=='https' for page in pages)
                    and not row.get('source_video') and not row.get('source_thumbnail'),
                    f'Invalid browser preview in {row["id"]}')
        if kind=='publisher-image' or row.get('source_platform')=='Web':
            figure=urlsplit(row.get('source_thumbnail',''))
            require(kind=='publisher-image' and row.get('source_platform')=='Web'
                    and figure.scheme=='https' and figure.netloc==urlsplit(row['source_url']).netloc
                    and figure.path not in ('','/') and not row.get('source_video'),
                    f'Invalid first-party figure in {row["id"]}')
        if kind in ('video-excerpt','source-image'):
            require(urlsplit(row['source_thumbnail']).netloc=='pbs.twimg.com',f'Invalid source thumbnail in {row["id"]}')
        if kind=='video-excerpt':
            require(urlsplit(row['source_video']).netloc=='video.twimg.com',f'Invalid source video in {row["id"]}')
        animated=kind=='video-excerpt' or (kind is None and bool(row.get('source_video')))
        sig=path.read_bytes()[:12]
        require(sig[:6] in (b'GIF87a',b'GIF89a') if animated else sig[:4]==b'RIFF' and sig[8:12]==b'WEBP',f'Unexpected preview format in {row["id"]}')
    film=data['launch_film']
    require(film['publisher']=='EvoLink AI' and film['model_url']=='https://evolink.ai/minimax-m4',
            'Unexpected MiniMax M4 film publisher or model page')
    asset=urlsplit(film['url'])
    require(asset.scheme=='https' and asset.netloc=='cdn.evolink.ai'
            and asset.path.startswith('/model-cards/minimax-m4/') and asset.path.endswith('/minimax-m4-launch-720p.mp4'),
            'Launch film must use the EvoLink MiniMax M4 video asset')
    require(re.fullmatch(r'[a-f0-9]{64}',film['sha256']) and film['duration']>0,'Missing launch film source metadata')
    poster=ROOT/film['cover']
    require(poster.is_file() and file_hash(poster)==film['cover_sha256'],'Launch film poster content mismatch')


def check_edition(data, locale, english):
    name=edition(locale)
    body=read_text(ROOT/name)
    parsed=Gallery(body)
    rows=data['cases']
    categories=data['categories']
    nav=['introduction','quick-start','news','menu',*categories,'related-repositories','acknowledge']
    require(body.startswith('<div align="center">') and '## ' in body,f'{name}: missing front door')
    expected_anchors=nav[:4]+[anchor for category in categories for anchor in (category,*[f'case-{row["number"]}' for row in rows if row['category']==category])]+nav[-2:]
    require(parsed.anchors==expected_anchors,f'{name}: unexpected section or case anchor order')
    intro=body.split('<a id="quick-start">',1)[0]
    require(f'**{len(rows)}**' in intro,f'{name}: wrong headline case count')
    all_badges=re.findall(r'\[!\[[^\]]+\]\(https://img\.shields\.io/badge/[^)]+\)\]\((README[^)]+)\)',body)
    require(all_badges==[edition(item) for item in data['locales']],f'{name}: missing language badges')
    film=data['launch_film']
    require(data['cover'] in parsed.images and film['cover'] in parsed.images,f'{name}: cover or film poster missing')
    poster_link=f'<a href="{film["url"]}"><img src="{film["cover"]}" '
    require(poster_link in intro and film['model_url'] in MARKDOWN_LINK.findall(intro)
            and film['url'] in MARKDOWN_LINK.findall(intro),f'{name}: incorrect launch-film or EvoLink model link')
    require(data['reference_repository'] in links(body),f'{name}: reference project missing')
    require(len(parsed.tables)==len(categories),f'{name}: category table count differs')
    if locale!='en':
        intro_pattern=r'<a id="introduction"></a>\s*## [^\n]+\s*([^\n]+)'
        require(re.search(intro_pattern,body)[1]!=re.search(intro_pattern,english)[1],f'{name}: edition text repeats English')
    counts=Counter(row['category'] for row in rows)
    for table,category in zip(parsed.tables,categories):
        require(all(len(row)==3 for row in table),f'{name}: {category} grid must have three cells per row')
        cells=[cell for row in table for cell in row]
        group=[row for row in rows if row['category']==category]
        require(re.search(rf'(?m)^- \[[^\n]+\]\(#{category}\) \({counts[category]}\)$',body),f'{name}: missing category count for {category}')
        require(len(cells)==((len(group)+2)//3)*3 and all(not any(cell.values()) for cell in cells[len(group):]),f'{name}: incorrect card padding for {category}')
        for cell,item in zip(cells,group):
            detail=detail_path(locale,item)
            require(cell['ids']==[f'case-{item["number"]}'] and cell['images']==[item['preview']],f'{name}: preview and case differ in {detail}')
            require(cell['links']==[detail,item['source_url'],item['author_url'],detail],f'{name}: source or detail link missing from {detail}')
            case_body=read_text(ROOT/detail)
            prefix='../' if locale=='en' else '../../'
            require({item['source_url'],item['output_url'],item['author_url'],prefix+item['preview'],f'{prefix}{name}#case-{item["number"]}'}<=links(case_body),f'{detail}: missing evidence link')
            require(ANCHOR.findall(case_body)==[f'case-{item["number"]}'] and f' · {item["date"]}' in case_body,f'{detail}: incorrect stable id or source date')
            require(re.search(r'(?m)^\*\*[^\n]+\*\*$',case_body),f'{detail}: missing takeaway')
            evidence={source['source_url'] for source in item.get('related_sources',[])}
            evidence.update(item.get('demo_pages',[]))
            require(evidence<=links(case_body),f'{detail}: missing grouped evidence link')
            if item.get('preview_kind')=='browser-demo':
                preview_link=f'<a href="{item["preview_source_url"]}"><img src="{prefix}{item["preview"]}" '
                require(preview_link in case_body,f'{detail}: browser preview must link to its source')
            if locale=='en':
                require(item.get('notes','') in case_body and item['takeaway'] in case_body,f'{detail}: source notes differ from catalog')
            else:
                require(item['takeaway'] not in case_body and prefix+detail_path('en',item) in links(case_body),f'{detail}: localized summary or English notes link missing')


def check_links():
    markdown={path:read_text(path) for path in ROOT.rglob('*.md')}
    checked=0
    for path,body in markdown.items():
        require(not PRIVATE_SOURCE.search(body),f'Private evidence link in {path.relative_to(ROOT)}')
        for ref in links(body):
            parts=urlsplit(ref)
            if parts.scheme or parts.netloc:
                continue
            target=(path.parent/unquote(parts.path)).resolve() if parts.path else path
            require(ROOT==target or ROOT in target.parents,f'{path.name}: local link escapes repository')
            require(target.exists(),f'{path.relative_to(ROOT)}: {ref} is absent')
            if parts.fragment:
                require(target in markdown and unquote(parts.fragment) in ANCHOR.findall(markdown[target]),f'{path.relative_to(ROOT)}: missing anchor {ref}')
            checked+=1
    return len(markdown),checked


def main():
    data=json.loads(read_text(ROOT/'data/catalog.json'))
    check_inventory(data)
    english=read_text(ROOT/'README.md')
    for locale in data['locales']:
        check_edition(data,locale,english)
    for path in SUPPORT_FILES:
        require((ROOT/path).is_file() and (ROOT/path).stat().st_size>35,f'Missing community or evidence file {path}')
    for path in (data['cover'],data['launch_film']['cover']):
        require((ROOT/path).is_file() and (ROOT/path).read_bytes()[8:12]==b'WEBP',f'Invalid cover {path}')
    page_count,checked=check_links()
    print(f'PASS · {len(data["cases"])} cases · {len(data["locales"])} editions · {page_count} Markdown files · {checked} internal destinations')

if __name__=='__main__':
    main()
