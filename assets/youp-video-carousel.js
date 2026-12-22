/* YOUP | Publicações verificadas, sem API paga. O YouTube só é carregado após clique. */
(() => {
 const root=document.getElementById('youpVideosWrapper'),track=document.getElementById('youpVideoTrack'),popular=document.getElementById('maisLidasWrapper'),dialog=document.getElementById('youpVideoDialog');
 if(!root||!track||!popular||!dialog)return;
 const prev=document.getElementById('youpVideoPrev'),next=document.getElementById('youpVideoNext'),player=document.getElementById('youpVideoPlayer'),watch=document.getElementById('youpVideoWatch');
 let ready=false,opener=null;
 function syncVisibility(){root.hidden=!ready||popular.style.display==='none';if(root.hidden&&dialog.open)dialog.close();if(!root.hidden)requestAnimationFrame(syncButtons)}
 function syncButtons(){prev.disabled=track.scrollLeft<=2;next.disabled=track.scrollLeft+track.clientWidth>=track.scrollWidth-3}
 function step(){const card=track.querySelector('.youp-video-card');return card?card.offsetWidth+parseFloat(getComputedStyle(track).gap||0):0}
 function move(dir){track.scrollBy({left:dir*step(),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
 prev.addEventListener('click',()=>move(-1));next.addEventListener('click',()=>move(1));
 track.addEventListener('scroll',syncButtons,{passive:true});window.addEventListener('resize',syncButtons);
 track.addEventListener('keydown',e=>{if(e.target===track&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();move(e.key==='ArrowRight'?1:-1)}});
 new MutationObserver(syncVisibility).observe(popular,{attributes:true,attributeFilter:['style','hidden']});
 function make(tag,cls,val){const el=document.createElement(tag);if(cls)el.className=cls;if(val!=null)el.textContent=val;return el}
 function openVideo(v,button){const url='https://www.youtube.com/watch?v='+v.id;
  if(typeof dialog.showModal!=='function'){window.open(url,'_blank','noopener,noreferrer');return}
  opener=button;document.getElementById('youpVideoDialogTitle').textContent=v.title;watch.href=url;player.replaceChildren();
  const frame=make('iframe','youp-video-player'+(v.format==='Short'?' is-short':''));frame.title='YouTube — '+v.title;frame.allow='accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';frame.referrerPolicy='strict-origin-when-cross-origin';frame.allowFullscreen=true;frame.src='https://www.youtube-nocookie.com/embed/'+v.id+'?autoplay=1&rel=0';player.append(frame);dialog.showModal()
 }
 dialog.querySelector('.youp-video-close').addEventListener('click',()=>dialog.close());
 dialog.addEventListener('close',()=>{player.replaceChildren();if(opener&&opener.isConnected&&!root.hidden)opener.focus();opener=null});
 dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
 function build(v){let card=make('article','youp-video-card'),button=make('button','youp-video-thumb');button.type='button';button.setAttribute('aria-label','Assistir '+v.title);
  let img=make('img');img.alt='';img.loading='lazy';img.decoding='async';
  const safeThumb=typeof v.thumbnail==='string'&&(/^data:image\/jpeg;base64,[A-Za-z0-9+/=]+$/.test(v.thumbnail)||v.thumbnail===('https://i.ytimg.com/vi/'+v.id+'/hqdefault.jpg'));
  img.src=safeThumb?v.thumbnail:'https://i.ytimg.com/vi/'+v.id+'/hqdefault.jpg';img.addEventListener('error',()=>{const fallback='https://i.ytimg.com/vi/'+v.id+'/hqdefault.jpg';if(img.src!==fallback)img.src=fallback;else img.remove()},{once:true});
  let play=make('span','youp-video-play','▶');play.setAttribute('aria-hidden','true');button.append(img,play);if(v.duration)button.append(make('span','youp-video-time',v.duration));button.addEventListener('click',()=>openVideo(v,button));
  let body=make('div','youp-video-body'),tag=(Number.isInteger(v.episode)?'EPISÓDIO '+v.episode+' · ':'')+(v.format==='Short'?'SHORT':'VÍDEO COMPLETO');
  body.append(make('span','youp-video-tag',tag),make('h4','',v.title));if(v.subtitle)body.append(make('p','',v.subtitle));card.append(button,body);return card
 }
 fetch('assets/youp-videos.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json()}).then(data=>{
 const seen=new Set(),videos=(Array.isArray(data.videos)?data.videos:[]).filter(v=>v&&typeof v.id==='string'&&/^[A-Za-z0-9_-]{11}$/.test(v.id)&&typeof v.title==='string'&&v.title.trim()&&Number.isFinite(Date.parse(v.published_at))&&Date.parse(v.published_at)<=Date.now()).sort((a,b)=>Date.parse(b.published_at)-Date.parse(a.published_at)).filter(v=>!seen.has(v.id)&&seen.add(v.id)).slice(0,3);
 if(!videos.length)return;track.replaceChildren(...videos.map(build));ready=true;syncVisibility()
 }).catch(()=>{root.hidden=true});
})();
