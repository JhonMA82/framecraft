import React from 'react';
import {AbsoluteFill, Audio, Composition, Img, Sequence, Easing, interpolate, registerRoot, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type Mark = { label: string; value: number };
export type Beat = { id: string; start: number; end: number; title: string; kicker: string; text: string;
  mode: 'flow'|'bars'|'map'|'type'|'layers'|'character'|'presenter'; marks: Mark[]; shape?: string; image?: string; color?: string; cueDuration?: number; mouth?: number[]; };
export type Film = { title: string; artist: string; background: string; foreground: string; accent: string; tail: string;
  fps: number; width: number; height: number; duration: number; audio: string; beats: Beat[] };

const ease = (n: number, start: number, end: number) => interpolate(n, [start, end], [0, 1],
  {extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.18,.75,.24,1)});

const Plate: React.FC<{b: Beat; p: Film; t: number}> = ({b,p,t}) => {
  const fg=p.foreground, ac=b.color || p.accent;
  if(b.mode==='flow') return <svg viewBox="0 0 720 500" width="100%">
    <defs><linearGradient id="wall" x2="1" y2="1"><stop stopColor={ac} stopOpacity=".7"/><stop offset="1" stopColor={p.tail}/></linearGradient></defs>
    <path d="M360 447C250 400 60 262 90 126C116 22 260 25 360 116C460 25 604 22 630 126C660 262 470 400 360 447Z" fill="url(#wall)" stroke={ac} strokeWidth="4"/>
    <path d="M225 104 Q208 210 296 270T391 402M477 106Q493 199 420 257T391 402" fill="none" stroke={fg} strokeOpacity=".4" strokeWidth="3"/>
    {b.marks.map((m,i)=>{const u=ease(t,i*.32,1.24+i*.32); const right=i%2===1;const x=right?465:249;
      return <g key={m.label} opacity={u}><path d={right?'M388 404 Q515 307 466 214T535 53':'M185 56Q216 136 230 211T330 389'} fill="none" stroke={i%2?fg:'#61d4ff'} strokeWidth="15" strokeLinecap="round" strokeDasharray={`${18+3*i} 13`} strokeDashoffset={(right?1:-1)*t*92}/>
      <circle cx={x} cy={225+i*32} r={15+8*Math.sin(t*6+i)} fill={i%2?fg:'#61d4ff'}/><text x={x+(right?35:-35)} y={228+i*32} textAnchor={right?'start':'end'} fill={fg} fontSize="22">{m.label}</text></g>})}
    </svg>;
  if(b.mode==='bars') return <div style={{display:'grid',gap:30}}>
    {b.marks.map((m,i)=>{const v=ease(t,.28*i,1.25+.28*i); const highest=Math.max(...b.marks.map(k=>k.value),1);
      return <div key={m.label}><div style={{display:'flex',justifyContent:'space-between',fontSize:p.width*.05,marginBottom:9}}><span>{m.label}</span><b>{Math.round(v*m.value)}</b></div>
      <div style={{height:28,borderRadius:4,background:p.tail}}><div style={{height:'100%',width:`${m.value/highest*100*v}%`,background:i%2?fg:ac,borderRadius:4}}/></div></div>})}</div>;
  if(b.mode==='map') return <svg viewBox="0 0 720 480" width="100%">
    <g fill="none" stroke={fg} strokeWidth="1" strokeOpacity=".19">{Array.from({length:10},(_,i)=><path key={i} d={`M0 ${i*50}H720M${i*75} 0V480`}/>)}</g>
    <path d={b.shape} fill={p.tail} stroke={ac} strokeWidth="4" strokeLinejoin="round" opacity={ease(t,0,1)}/>
    {b.marks.map((m,i)=>{const x=Math.floor(m.value/1000),y=m.value%1000; const v=ease(t,i*.45,1.3+i*.45);
      return <g key={m.label} opacity={v}><circle cx={x} cy={y} r={(1+(t+i)%1)*13} fill="none" stroke={ac} strokeWidth="3"/><circle cx={x} cy={y} r="7" fill={ac}/><text x={x > 525 ? x-13 : x+13} textAnchor={x > 525 ? "end" : "start"} y={y-12} fontSize="18" fill={fg}>{m.label}</text></g>;})}</svg>;
  if(b.mode==='type') return <div style={{fontWeight:860,letterSpacing:'-.04em',lineHeight:1.01}}>
    {b.marks.map((m,i)=>{const w=ease(t,i*.4,i*.4+.6);return <div key={m.label} style={{fontSize:Math.min(p.width*.148,p.width*.79/Math.max(4,m.label.length*.73)),opacity:w,transform:`translateY(${(1-w)*60}px)`,color:i%2?fg:ac}}>{m.label}</div>;})}</div>;
  if(b.mode==='presenter') {
    const vowel = b.mouth?.[Math.floor(t*p.fps)] || 0;
    return <svg viewBox="0 0 720 500" width="100%">
      <circle cx="360" cy="245" r="231" fill={p.tail}/>
      <path d="M145 500Q151 370 302 358L425 359Q540 373 575 500Z" fill={ac}/>
      <path d="M291 380V310H429V380L360 438Z" fill="#bc825b"/>
      <ellipse cx="359" cy="232" rx="113" ry="142" fill="#dfaa77"/>
      <path d="M243 217Q235 66 366 61Q511 77 472 213L439 150Q367 174 289 143Z" fill={p.background}/>
      <path d="M284 216q24-11 48 0M389 216q24-11 48 0" fill="none" stroke={p.background} strokeWidth="7"/>
      <ellipse cx="308" cy="237" rx="8" ry={3+5*Math.abs(Math.sin(t*.9))} fill={p.background}/>
      <ellipse cx="412" cy="237" rx="8" ry={3+5*Math.abs(Math.sin(t*.9))} fill={p.background}/>
      <path d="M359 232l-13 46h21" fill="none" stroke="#936447" strokeWidth="5"/>
      <ellipse cx="360" cy="308" rx={26-8*vowel} ry={3+13*vowel} fill={p.background}/>
      <path d="M295 379l65 59 68-59" stroke={p.foreground} strokeWidth="4" fill="none"/></svg>;
  }
  if(b.image) return <div style={{height:430,overflow:'hidden',border:'1px solid '+ac}}><Img src={staticFile(b.image)} style={{width:'100%',height:'100%',objectFit:'cover',transform:`scale(${1+.14*ease(t,0,5)})`}}/></div>;
  return <svg viewBox="0 0 720 480" width="100%">
    {[3,2,1,0].map((i)=><path key={i} d={`M0 ${210+i*69}L160 ${92+i*71}L287 ${194+i*59}L468 ${62+i*89}L726 ${236+i*54}V500H0Z`}
      fill={i%2?ac:p.tail} opacity={.18+i*.20} transform={`translate(${(i-1)*32*ease(t,0,5)} 0)`}/>)}
    {b.mode==='layers' && <g opacity={ease(t,.2,1.1)}>
      <path d={b.id==='s1'?'M80 292C195 222 339 286 472 185S603 155 642 116':b.id==='s2'?
        'M61 320C176 297 234 171 361 171S532 293 647 148':'M66 344Q231 214 386 247T664 126'} fill="none" stroke={fg}
        strokeWidth="4" strokeDasharray="9 9" strokeDashoffset={-t*20}/>
      <path d="M118 338h485M118 351h433" stroke={fg} strokeOpacity=".48" strokeWidth="2"/>
      <circle cx={110+510*ease(t,0,7)} cy={288-108*ease(t,0,7)+21*Math.sin(t*1.8)} r="7" fill={fg}/></g>}
    {b.mode==='character'&&<g transform={`translate(${85+385*ease(t,0,5)} ${339+6*Math.sin(t*12)})`}><path d="M-34 0Q0-65 34 0Z" fill={ac}/><circle cy="-56" r="15" fill={fg}/><path d="M4-53l-11-5M0-19l31 29M0-19l-24 36" stroke={fg} strokeWidth="7" strokeLinecap="round"/></g>}
    {b.mode==='character' && <g transform="translate(542 389)" opacity={ease(t,2,3.5)}>
      <path d="M-25 0h50l-12 45h-26Z" fill={fg}/><path d={b.id==='s3'?'M0 0Q-3 -49 -20 -48Q-38 -48 0 -25Q35 -69 40 -52Q46 -37 0 -14':'M-8 0Q0 -13 8 0'} fill={ac}/></g>}
  </svg>;
};

const Shot:React.FC<{b:Beat;p:Film}> = ({b,p}) => {
  const frame=useCurrentFrame(), {fps}=useVideoConfig(),t=frame/fps, progress=ease(t,0,.7), duration=b.end-b.start;
  const words=b.text.split(/\s+/); const chunks=[] as string[];for(let i=0;i<words.length;i+=4)chunks.push(words.slice(i,i+4).join(' '));
  const index=Math.max(0,Math.min(chunks.length-1,Math.floor(t*chunks.length/(b.cueDuration||duration))));
  return <AbsoluteFill style={{background:p.background,color:p.foreground,fontFamily:'DejaVu Sans, sans-serif',padding:'8% 8%',
    backgroundImage:`radial-gradient(ellipse at 82% 30%, ${p.tail} 0, transparent 63%)`}}>
    <div style={{fontSize:p.width*.034,borderBottom:'1px solid '+p.accent,paddingBottom:16,letterSpacing:3,textTransform:'uppercase'}}>{p.artist} / {b.kicker}</div>
    <h1 style={{fontSize:p.width*.115,lineHeight:1.02,letterSpacing:'-.04em',overflowWrap:'anywhere',margin:'9% 0 4%',opacity:progress,transform:`translateX(${(1-progress)*45}px)`}}>{b.title}</h1>
    <div style={{marginTop:'8%'}}><Plate b={b} p={p} t={t}/></div>
    <div style={{position:'absolute',bottom:'10%',left:'8%',right:'8%',display:'flex',justifyContent:'center'}}>
      <span style={{padding:'12px 22px',background:p.background,fontSize:p.width*.042,borderBottom:'3px solid '+p.accent}}>{t <= (b.cueDuration||duration) ? chunks[index] : ''}</span></div>
    <div style={{position:'absolute',bottom:'5%',height:3,background:p.accent,width:`${84*ease(t,0,duration)}%`}}/>
  </AbsoluteFill>;
};

export const SequenceFilm:React.FC<Film> = p => <AbsoluteFill style={{background:p.background}}>
  {p.audio&&<Audio src={staticFile(p.audio)}/>}
  {p.beats.map(b=><Sequence key={b.id} from={Math.round(b.start*p.fps)} durationInFrames={Math.round((b.end-b.start)*p.fps)}
     name={b.title}><Shot b={b} p={p}/></Sequence>)}
</AbsoluteFill>;

const defaults:Film={title:'Frame Craft',artist:'Frame Craft',background:'#10182b',foreground:'#eaf7fe',accent:'#72eece',
  tail:'#294568',fps:30,width:1080,height:1920,duration:30,audio:'',beats:[]};
const Root=()=> <Composition id="FrameCraftFilm" component={SequenceFilm} fps={30} width={1080} height={1920}
  durationInFrames={900} defaultProps={defaults}
  calculateMetadata={({props})=>({fps:props.fps,width:props.width,height:props.height,durationInFrames:Math.round(props.fps*props.duration)})}/>;
registerRoot(Root);
