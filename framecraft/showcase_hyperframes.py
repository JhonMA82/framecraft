"""Author a local, seek-safe GSAP composition using a pinned registry title."""
from html import escape
import re
import shutil

from .core import Error, HOME, file_hash, write
from .montage import dispatch

TITLE_SHA = '58cd8cdf8dec492f9c7a79561c856105b731ebecfe847c8bab6d0d8b121ea9ef'


def author(path, film):
    workspace = path/'hyperframes'
    workspace.mkdir(exist_ok=True)
    source = workspace/'compositions/hw-title.html'
    original = source.with_name('hw-title-original.html')
    if not original.is_file():
        dispatch(['registry', path.name, 'hw-title'])
        if file_hash(source) != TITLE_SHA:
            raise Error('El bloque hw-title cambió. Revisa el catálogo antes de aplicar una adaptación.')
        shutil.copyfile(source, original)
    shutil.copyfile(HOME/'hyperframes/node_modules/gsap/dist/gsap.min.js', workspace/'gsap.min.js')
    shutil.copyfile(path/'assets/voice.wav',workspace/'voice.wav')
    width, height, duration = (film[x] for x in ('width','height','duration'))
    block = original.read_text(encoding='utf-8')
    block = block.replace('https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js','../gsap.min.js')
    block = block.replace('url("assets/fonts/','url("../assets/fonts/')
    block = block.replace('shine like the star you are', 'Una palabra pesa')
    block = block.replace('fontSize: 120,','fontSize: 150,')
    write(source,block)
    # Mount the registry snippet directly so its local timeline is a child
    # of the host seekable timeline rather than a second runtime root.
    style = re.search(r'<style>(.*?)</style>', block, flags=re.S)[1].replace('url("../assets/','url("assets/')
    style = re.sub(r'(?s)\*\s*,\s*\*::before,.*?(?=#hw-t-root)', '\n', style, count=1)
    body = re.search(r'<body>(.*?)</body>', block, flags=re.S)[1]
    markup, script = body.split('<script>',1)
    markup = re.sub(r'\sdata-(?:composition-id|width|height|start|duration|track-index)="[^"]+"','',markup)
    markup = markup.replace('class="clip"','')
    script = script.split('</script>',1)[0].replace('window.__timelines["hw-title"] = tl;', 'window.framecraftRegistryTitle = tl;')
    script = script.replace('gsap.timeline(', 'new gsap.core.Timeline(')
    clips = []
    animations = []
    for index, beat in enumerate(film['beats']):
        ident=f'beat-{index}'
        start=beat['start']
        length=beat['end']-start
        cue_length = beat.get('cueDuration', length)
        words=beat['text'].split()
        phrases=[escape(' '.join(words[i:i+5])) for i in range(0,len(words),5)]
        captions=''.join(
            f'<div id="caption-{index}-{n}" class="caption clip" data-start="{start+n*cue_length/len(phrases):.3f}" '
            f'data-duration="{cue_length/len(phrases):.3f}" data-track-index="2">{phrase}</div>'
            for n,phrase in enumerate(phrases))
        lines=''.join(f'<span>{escape(mark["label"])}</span>' for mark in beat['marks'])
        clips.append(f'''<section id="{ident}" class="shot clip" data-start="{start}" data-duration="{length}" data-track-index="1">
          <div class="metadata">{escape(film['artist'])} / {escape(beat['kicker'])}</div>
          <div class="rule"></div><div class="mass"></div>
          <div class="letters">{lines}</div>
          </section>{captions}''')
        animations.extend([
            f't.from("#{ident} .letters span",{{y:90,opacity:0,filter:"blur(8px)",stagger:.23,duration:.68,ease:"power3.out"}},{start+.14});',
            f't.fromTo("#{ident} .rule",{{scaleX:0}},{{scaleX:1,duration:{length},ease:"none"}},{start});',
            f't.to("#{ident} .mass",{{rotation:{135+index*31},scale:1.4,duration:{length},ease:"sine.inOut"}},{start});',
        ])
    block_scale=width/1920
    block_start=film['beats'][1]['start']+1.0
    html=f'''<!doctype html><html lang="es"><meta charset="utf-8"><script src="gsap.min.js"></script>
    <style>*{{box-sizing:border-box}}body{{margin:0;background:{film['background']};font-family:"DejaVu Sans",sans-serif}}
    #stage{{position:relative;width:{width}px;height:{height}px;overflow:hidden;color:{film['foreground']};background:{film['background']}}}
    .shot{{position:absolute;inset:0;overflow:hidden;background:linear-gradient(145deg,{film['background']},{film['tail']})}}
    .metadata{{position:absolute;left:8%;right:8%;top:7%;font-size:{round(width*.026)}px;letter-spacing:3px;text-transform:uppercase}}
    .rule{{position:absolute;left:8%;right:8%;top:11.8%;height:3px;background:{film['accent']};transform-origin:left}}
    .mass{{position:absolute;top:28%;right:-17%;width:84%;aspect-ratio:1;border:2px solid {film['accent']};border-radius:100px;
      background:repeating-linear-gradient(0deg,transparent 0 22px,#ffffff12 22px 23px);transform:rotate(32deg)}}
    .letters{{position:absolute;top:31%;left:9%;width:83%;display:flex;flex-direction:column;gap:8px;font-weight:900;
      font-size:{round(width*.107)}px;letter-spacing:-.055em;line-height:.94}}
    .letters span:nth-child(odd){{color:{film['accent']}}}
    .caption{{position:absolute;bottom:10%;left:10%;right:10%;text-align:center;font-size:{round(width*.042)}px;line-height:1.22;
      background:{film['background']};padding:13px;z-index:5}}
    #registry-title{{position:absolute;top:{round(height*.55)}px;left:0;width:1920px;height:1080px;transform:scale({block_scale});transform-origin:top left;z-index:3}}
    </style><div id="stage" data-composition-id="fc-kinetic" data-start="0" data-duration="{duration}" data-width="{width}" data-height="{height}">
    <audio id="narration" class="clip" src="voice.wav" data-start="0" data-duration="{duration}" data-track-index="0"></audio>
    {''.join(clips)}
    <div id="registry-title"><!-- Registry hw-title, checksum in hyperframes.lock.json -->
    <style>{style}</style>{markup}</div>
    </div><script>{script}
    window.__timelines=window.__timelines||{{}};
    const t=gsap.timeline({{paused:true}});
    t.set("#registry-title",{{visibility:"hidden"}},0);
    t.set("#registry-title",{{visibility:"visible"}},{block_start});
    t.add(window.framecraftRegistryTitle.paused(false),{block_start});
    t.set("#registry-title",{{visibility:"hidden"}},{block_start+6});
    {''.join(animations)}
    window.__timelines["fc-kinetic"]=t;
    </script></html>'''
    write(workspace/'index.html',html)
