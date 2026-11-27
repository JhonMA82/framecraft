"""Generate an editable offline showcase through real OpenMontage stage transitions."""
import argparse
from pathlib import Path
import json
import math
import os
import shutil
import subprocess
import struct
import wave

from framecraft import media
from framecraft.core import read, save, write
from framecraft.montage import dispatch, root, worker, location

ROOT = Path(__file__).resolve().parent.parent
V = {'version': '1.0'}


def soundtrack(path, duration, theme, starts):
    """Original, rendered fixture bed. Notes alternate with scene punctuations."""
    roots = ([98, 146.83, 130.81, 110] if theme == 'cinematic-documentary'
             else [130.81, 174.61, 164.81, 146.83])
    rate = 24000
    with wave.open(str(path), 'wb') as output:
        output.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        for second in range(math.ceil(duration)):
            buffer = bytearray()
            for i in range(min(rate, max(0, round((duration-second)*rate)))):
                t = second + i/rate
                beat = t % 2
                note = roots[int(t/2) % len(roots)]
                envelope = min(1, beat*12) * (1-beat/2)**2
                previous = max((x for x in starts if x <= t), default=0)
                hit = (t-previous)
                impact = math.sin(2*math.pi*74*hit) * math.exp(-17*hit) if hit < .35 else 0
                value = (.031 * envelope*(math.sin(2*math.pi*note*t)
                         + .23*math.sin(3*math.pi*note*t)) + .026*impact)
                fade = min(1, t*3, max(0, duration-t)*3)
                buffer.extend(struct.pack('<h', round(value*fade*32767)))
            output.writeframesraw(buffer)


def setup_audio(path, scenes, duration, fps, theme, profile=None):
    speech, cue_times, natural = [], [], []
    for i, shot in enumerate(scenes):
        local = path/'assets'/f'voice-{i}.wav'
        media.voice_fixture(local, shot[3])
        natural.append(media.duration(local, 'audio'))
    # Use real speech lengths as the minimum for each shot; distribute the
    # remaining space with measured rhythm weights when a reference exists.
    total_frames = duration*fps
    shares = profile['pacing']['shot_weights'] if profile else []
    weights = [shares[n % len(shares)] if shares else 1 for n in range(len(scenes))]
    required = [math.ceil((sec + .34)*fps) for sec in natural]
    spare = total_frames - sum(required)
    if spare < 0:
        raise ValueError('El guion excede la duración; acórtalo antes de renderizar.')
    cursor, times = 0, []
    for i, shot in enumerate(scenes):
        allotment = required[i] + math.floor(spare*weights[i]/sum(weights))
        end = cursor+allotment if i+1<len(scenes) else total_frames
        times.append((cursor/fps,end/fps))
        seconds = (end-cursor)/fps
        cursor = end
        normalized = path/'assets'/f'beat-{i}.wav'
        media.ff(['-v','error','-i',path/'assets'/f'voice-{i}.wav','-af','apad,loudnorm=I=-16:TP=-2:LRA=8',
                  '-t',str(seconds),'-ar','48000','-ac','2',normalized])
        speech.append(normalized)
        cue_times.append(round(natural[i],3))
    concat = path/'assets/cues.txt'
    write(concat, '\n'.join(f"file '{p.name}'" for p in speech))
    dry = path/'assets/voice-dry.wav'
    media.ff(['-v','error','-f','concat','-safe','1','-i',concat,'-c:a','pcm_s16le',dry])
    music = path/'assets/score.wav'
    soundtrack(music,duration,theme,[x[0] for x in times])
    media.ff(['-v','error','-i',dry,'-i',music,'-filter_complex',
              '[0:a][1:a]amix=inputs=2:normalize=0,alimiter=limit=.88:level=0',
              '-ar','48000','-ac','2',path/'assets/voice.wav'])
    return times, cue_times


def mouth_envelope(file, fps, length):
    measurements = []
    with wave.open(str(file), 'rb') as clip:
        for frame in range(round(length*fps)):
            start = round(frame*clip.getframerate()/fps)
            end = round((frame+1)*clip.getframerate()/fps)
            if start >= clip.getnframes():
                measurements.append(0)
                continue
            clip.setpos(start)
            samples = [sample[0] for sample in struct.iter_unpack('<h',clip.readframes(end-start))]
            rms = math.sqrt(sum(sample*sample for sample in samples)/max(1,len(samples)))
            measurements.append(round(min(1,rms/4600),4))
    return measurements


def geographical_geometry():
    composer = location()/'remotion-composer'
    script = """const t=require('topojson-client');const d=require('d3-geo');
    const top=require('world-atlas/countries-110m.json');
    const geo=t.feature(top,top.objects.countries).features.find(x=>x.id==='484');
    const p=d.geoMercator().fitExtent([[68,26],[688,468]],geo);
    console.log(JSON.stringify({path:d.geoPath(p)(geo),markers:[[-119,18],[-113,28],[-91,25],[-89,20]].map(p)}));"""
    return json.loads(subprocess.check_output(['node','-e',script],cwd=composer,text=True))


def research(data):
    titles = ['Project brief','Timing and narration','Compositional plan','OpenMontage authoring','Frame Craft fixture declaration']
    base = 'https://github.com/OpenMontageInc/OpenMontage'
    # These sources describe production technique. They are not used to invent factual research on real-world topics.
    sources = [{'url':base+suffix,'title':title,'used_for':'Método y procedencia de la prueba local'}
               for suffix,title in zip(('', '/blob/main/AGENT_GUIDE.md','/tree/main/pipeline_defs','/tree/main/skills','/tree/main/schemas'),titles)]
    return V | {'topic':data['title'],'research_date':'2026-11-26',
                'landscape':{'existing_content':[{'title':x['title'],'source':x['url'],'angle':'Procedimiento',
                   'what_it_covers':'Estructura de producción'} for x in sources[:3]],
                   'saturated_angles':[],'underserved_gaps':['Composición del material de prueba']},
                'data_points':[{'claim':'Prueba de método: '+x['title'],'source_url':x['url'],'credibility':'primary_source'} for x in sources[:3]],
                'audience_insights':{'common_questions':['Qué se verá','Qué recursos usa','Cómo reproducirlo'],
                                     'misconceptions':[],'knowledge_level':'introductorio'},
                'angles_discovered':[{'name':s[0],'hook':s[1],'type':'narrative','why_now':'Prueba del flujo'} for s in data['scenes'][:3]],
                'sources':sources}


def proposal(data, duration, kind, renderer):
    options = [{'id':f'c{i}','title':shot[0],'hook':shot[1],'narrative_structure':'journey',
                'visual_approach':shot[2],'target_duration_seconds':duration,'why_this_works':shot[3]}
               for i,shot in enumerate(data['scenes'][:3])]
    return V | {'concept_options':options,'selected_concept':{'concept_id':'c0','rationale':'Apertura del guion de muestra'},
                'production_plan':{'pipeline':kind,'stages':[],'render_runtime':renderer,'composition_mode':'atelier'},
                'cost_estimate':{'total_estimated_usd':0,'line_items':[],'budget_verdict':'within_budget'},
                'approval':{'status':'pending'}}


def prepare(args):
    data = read(ROOT/'examples/native-showcase.json')[args.case]
    project = root()/args.id
    if not project.exists():
        result = dispatch(['start',args.id,data['title'],'--style',data['style'],'--renderer',args.renderer,
                           '--duration',str(args.duration),'--width',str(args.width),'--height',str(args.height),
                           '--fps',str(args.fps),*(['--reference',args.reference] if args.reference else [])])
        dispatch(['authorize',args.id])
    meta = read(project/'project-manifest.json')
    kind = meta['montage']['pipeline']
    duration = args.duration
    fps = args.fps
    profile = read(project/'artifacts-reference.json') if args.reference else None
    times, cue_times = setup_audio(project,data['scenes'],duration,fps,data['style'],profile)
    basics = {'title':data['title'],'artist':data['artist'],'fps':fps,'width':args.width,'height':args.height,
              'duration':duration,'audio':'voice.wav'}
    basics.update(dict(zip(('background','foreground','accent','tail'),data['palette'])))
    if args.reference:
        measured = read(project/'artifacts-reference.json')
        basics['background'] = measured['brand_suggestion']['background']
        color = measured['brand_suggestion']['accent']
        channels = [int(color[i:i+2],16) for i in (1,3,5)]
        # Preserve hue while bringing text accents into the mobile contrast range.
        basics['accent'] = '#%02x%02x%02x' % tuple(round(x*.68 + 255*.32) for x in channels)
        weights = measured['pacing']['shot_weights']
        for n, scene in enumerate(data['scenes']):
            scene[1] = f'{scene[1]} · ritmo {round(weights[min(n,len(weights)-1)]*100)}%'
    geo = geographical_geometry() if args.case=='maps' else None
    beats = []
    for i,scene in enumerate(data['scenes']):
        start,end=times[i]
        points=[{'label':m if isinstance(m,str) else m[0],'value':n if isinstance(m,str) else m[1]} for n,m in enumerate(scene[4])]
        beat={'id':f's{i+1}','start':start,'end':end,'title':scene[0],'kicker':scene[1],
              'mode':scene[2],'text':scene[3],'marks':points,'cueDuration':cue_times[i]}
        if beat['mode']=='presenter':
            beat['mouth']=mouth_envelope(project/'assets'/f'beat-{i}.wav',fps,end-start)
        if geo:
            coords = {name:[round(x),round(y)] for name,(x,y) in zip(('Pacífico','Golfo de California','Golfo de México','Yucatán'),geo['markers'])}
            beat['shape']=geo['path']
            for mark in points:
                xy=coords['Golfo de México' if mark['label']=='Golfo' else mark['label']]
                mark['value']=xy[0]*1000+xy[1]
        beats.append(beat)
    basics['beats']=beats
    captions = []
    group = 5 if args.renderer == 'hyperframes' else 4
    for b in beats:
        words = b['text'].split()
        chunks = [' '.join(words[i:i+group]) for i in range(0,len(words),group)]
        for index, text in enumerate(chunks):
            start = b['start'] + b['cueDuration']*index/len(chunks)
            end = b['start'] + b['cueDuration']*(index+1)/len(chunks)
            captions.append((start,end,text))
    write(project/'subtitles.srt','\n\n'.join(
        f'{i}\n{media.timestamp(start)} --> {media.timestamp(end)}\n{text}'
        for i,(start,end,text) in enumerate(captions,1))+'\n')
    workspace=project/'editable-project'
    public=workspace/'public'
    public.mkdir(exist_ok=True)
    shutil.copyfile(project/'assets/voice.wav',public/'voice.wav')
    save(workspace/'film.json',basics)
    shutil.copyfile(ROOT/'recipes/visual-sequences.tsx',workspace/'index.tsx')
    brief = V | {'title':data['title'],'hook':beats[0]['title'],'key_points':[b['text'] for b in beats],
                 'tone':'explicativo','style':data['style'],'target_platform':'generic','target_duration_seconds':duration}
    plan=V | {'scenes':[{'id':b['id'],'type':'animation','description':b['title'],'start_seconds':b['start'],'end_seconds':b['end']} for b in beats]}
    script=V | {'title':data['title'],'total_duration_seconds':duration,
                 'sections':[{'id':b['id'],'text':b['text'],'start_seconds':b['start'],'end_seconds':b['end']} for b in beats]}
    assets=V | {'assets':[
        {'id':'voice','type':'narration','path':'assets/voice-dry.wav','source_tool':'FFmpeg Flite','scene_id':'all'},
        {'id':'score','type':'music','path':'assets/score.wav','source_tool':'Frame Craft original fixture','scene_id':'all'},
        {'id':'captions','type':'subtitle','path':'subtitles.srt','source_tool':'Frame Craft measured clip windows','scene_id':'all'},
    ]}
    edit=V | {'cuts':[],'render_runtime':args.renderer,'composition_mode':'atelier',
              'bespoke':{'entry':'editable-project/index.tsx','composition_id':'FrameCraftFilm',
                         'art_direction':f'{data["artist"]}: {args.case} con sistema de animación parametrizado',
                         'public_dir':'editable-project/public','props_path':'editable-project/film.json','concurrency':2}}
    values={'idea':{'brief':brief},'research':{'research_brief':research(data)},
            'proposal':{'proposal_packet':proposal(data,duration,kind,args.renderer)},
            'script':{'script':script},'scene_plan':{'scene_plan':plan},'assets':{'asset_manifest':assets},
            'edit':{'edit_decisions':edit}}
    for _ in range(14):
        step=dispatch(['next',args.id])['stage']
        if step in {'compose','publish',None}:
            break
        stage_file=workspace/'stage-input.json'
        save(stage_file,values[step])
        dispatch(['submit',args.id,str(stage_file)])
    if args.renderer=='hyperframes':
        from framecraft.showcase_hyperframes import author
        author(project,basics)
    return project


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('case',choices=read(ROOT/'examples/native-showcase.json'))
    parser.add_argument('id')
    parser.add_argument('--duration',type=int,default=30)
    parser.add_argument('--fps',type=int,default=30)
    parser.add_argument('--width',type=int,default=1080)
    parser.add_argument('--height',type=int,default=1920)
    parser.add_argument('--reference')
    parser.add_argument('--renderer',choices=['remotion','hyperframes'],default='remotion')
    args=parser.parse_args()
    path=prepare(args)
    result=dispatch(['render',args.id])
    print(json.dumps({'project':str(path),'candidate':result['candidate'],
                      'review_candidate_sha256':result['render_report']['metadata']['candidate_sha256'],
                      'review_frames':result['render_report']['metadata']['framecraft_quality']['review_frames']},ensure_ascii=False))

if __name__=='__main__':
    main()
