// Galerias (transições, filtros, efeitos, textos, legendas), prévia WebGL das transições e painel da direita.
// Carregado depois do script principal do index.html: usa e substitui funções dele.

// ---------- transições: mesmas fórmulas do filtro xfade do ffmpeg (P = quanto falta: 1 no começo, 0 no fim) ----------
const GL_TRANS={
 'Básicas':{fade:['Esmaecer','o=mix(B,A,P);'],fadeblack:['Apagar e acender','o=P>.5?A*(P*2.-1.):B*(1.-P*2.);'],fadewhite:['Flash branco','o=P>.5?mix(vec4(1),A,P*2.-1.):mix(B,vec4(1),P*2.);'],
  dissolve:['Dissolver','o=(rnd(p)*2.+P*2.-1.5)>=.5?A:B;']},
 'Deslizar':{slideleft:['Deslizar ←','o=dz(uv.x-P,uv.y,vec2(fract(uv.x-P),uv.y));'],slideright:['Deslizar →','o=dz(uv.x+P,uv.y,vec2(fract(uv.x+P),uv.y));'],
  slideup:['Deslizar ↑','o=dz(uv.x,uv.y-P,vec2(uv.x,fract(uv.y-P)));'],slidedown:['Deslizar ↓','o=dz(uv.x,uv.y+P,vec2(uv.x,fract(uv.y+P)));'],
  coverleft:['Cobrir ←','float z=uv.x-P;o=dentro(z)?tb(vec2(z,uv.y)):A;'],coverright:['Cobrir →','float z=uv.x+P;o=dentro(z)?tb(vec2(z,uv.y)):A;'],
  coverup:['Cobrir ↑','float z=uv.y-P;o=dentro(z)?tb(vec2(uv.x,z)):A;'],coverdown:['Cobrir ↓','float z=uv.y+P;o=dentro(z)?tb(vec2(uv.x,z)):A;'],
  revealleft:['Revelar ←','float z=uv.x-P;o=dentro(z)?B:ta(vec2(fract(z),uv.y));'],revealright:['Revelar →','float z=uv.x+P;o=dentro(z)?B:ta(vec2(fract(z),uv.y));'],
  revealup:['Revelar ↑','float z=uv.y-P;o=dentro(z)?B:ta(vec2(uv.x,fract(z)));'],revealdown:['Revelar ↓','float z=uv.y+P;o=dentro(z)?B:ta(vec2(uv.x,fract(z)));'],
  squeezeh:['Espremer ↕','float z=.5+(uv.y-.5)/max(P,.001);o=dentro(z)?ta(vec2(uv.x,z)):B;'],squeezev:['Espremer ↔','float z=.5+(uv.x-.5)/max(P,.001);o=dentro(z)?ta(vec2(z,uv.y)):B;']},
 'Cortinas':{wipeleft:['Cortina ←','o=uv.x>P?B:A;'],wiperight:['Cortina →','o=uv.x>1.-P?A:B;'],wipeup:['Cortina ↑','o=uv.y>P?B:A;'],wipedown:['Cortina ↓','o=uv.y>1.-P?A:B;'],
  smoothleft:['Varrer ←','o=mix(A,B,ss(0.,1.,1.+uv.x-P*2.));'],smoothright:['Varrer →','o=mix(A,B,ss(0.,1.,2.-uv.x-P*2.));'],smoothup:['Varrer ↑','o=mix(A,B,ss(0.,1.,1.+uv.y-P*2.));'],smoothdown:['Varrer ↓','o=mix(A,B,ss(0.,1.,2.-uv.y-P*2.));'],
  wipetl:['Canto sup. esq.','o=(uv.y<=P&&uv.x<=P)?A:B;'],wipetr:['Canto sup. dir.','o=(uv.y<=P&&uv.x>1.-P)?A:B;'],wipebl:['Canto inf. esq.','o=(uv.y>1.-P&&uv.x<=P)?A:B;'],wipebr:['Canto inf. dir.','o=(uv.y>1.-P&&uv.x>1.-P)?A:B;'],
  diagtl:['Diagonal ↖','o=mix(A,B,ss(0.,1.,1.+uv.x*uv.y-P*2.));'],diagtr:['Diagonal ↗','o=mix(A,B,ss(0.,1.,1.+(1.-uv.x)*uv.y-P*2.));'],diagbl:['Diagonal ↙','o=mix(A,B,ss(0.,1.,1.+uv.x*(1.-uv.y)-P*2.));'],diagbr:['Diagonal ↘','o=mix(A,B,ss(0.,1.,1.+(1.-uv.x)*(1.-uv.y)-P*2.));']},
 'Formas':{circleopen:['Círculo abre','float s=length(p-R*.5)/length(R*.5)+(P-.5)*3.;o=mix(B,A,ss(0.,1.,s));'],circleclose:['Círculo fecha','float s=length(p-R*.5)/length(R*.5)+(.5-P)*3.;o=mix(A,B,ss(0.,1.,s));'],
  circlecrop:['Círculo preto','float z=pow(2.*abs(P-.5),3.)*length(R*.5);o=length(p-R*.5)>z?vec4(0,0,0,1):(P<.5?B:A);'],rectcrop:['Retângulo','vec2 z=R*abs(P-.5),d=abs(p-R*.5);o=(d.x<z.x&&d.y<z.y)?(P<.5?B:A):vec4(0,0,0,1);'],
  vertopen:['Portas abrem','o=mix(A,B,ss(0.,1.,2.-abs(uv.x*2.-1.)-P*2.));'],vertclose:['Portas fecham','o=mix(A,B,ss(0.,1.,1.+abs(uv.x*2.-1.)-P*2.));'],horzopen:['Abrir na vertical','o=mix(A,B,ss(0.,1.,2.-abs(uv.y*2.-1.)-P*2.));'],horzclose:['Fechar na vertical','o=mix(A,B,ss(0.,1.,1.+abs(uv.y*2.-1.)-P*2.));'],
  radial:['Relógio','float s=atan(p.x-R.x*.5,p.y-R.y*.5)-(P-.5)*7.85398;o=mix(A,B,ss(0.,1.,s));']},
 'Estilo':{zoomin:['Zoom','float z=ss(.5,1.,P);o=mix(B,ta((uv-.5)*z+.5),ss(0.,.5,P));'],hblur:['Borrão','float d=P>.5?(1.-P)*2.:P*2.;vec4 s=vec4(0);for(int i=0;i<40;i++){vec2 q=vec2(min(uv.x+d*.5*float(i)/40.,1.),uv.y);s+=mix(tb(q),ta(q),P);}o=s/40.;'],
  pixelize:['Pixels','float d=ceil(min(P,1.-P)*50.)/50.,s=2.*d*R.x/20.;vec2 q=d>0.?min((floor(p/s)+.5)*s,R-1.)/R:uv;o=mix(tb(q),ta(q),P);'],
  hlslice:['Fatias ←','float s=ss(-.5,0.,uv.x-(1.-P)*1.5);s=ss(-.5,0.,uv.x-P*1.5);o=mix(A,B,s<=fract(10.*uv.x)?0.:1.);'],hrslice:['Fatias →','float x=1.-uv.x,s=ss(-.5,0.,x-P*1.5);o=mix(A,B,s<=fract(10.*x)?0.:1.);'],
  vuslice:['Fatias ↑','float s=ss(-.5,0.,uv.y-P*1.5);o=mix(A,B,s<=fract(10.*uv.y)?0.:1.);'],vdslice:['Fatias ↓','float y=1.-uv.y,s=ss(-.5,0.,y-P*1.5);o=mix(A,B,s<=fract(10.*y)?0.:1.);'],
  hlwind:['Vento ←','o=mix(A,B,ss(0.,-.2,(1.-uv.x)*.8+.2*rnd(vec2(0,p.y))-(1.-P)*1.2));'],hrwind:['Vento →','o=mix(A,B,ss(0.,-.2,uv.x*.8+.2*rnd(vec2(0,p.y))-(1.-P)*1.2));'],
  vuwind:['Vento ↑','o=mix(A,B,ss(0.,-.2,(1.-uv.y)*.8+.2*rnd(vec2(p.x,0))-(1.-P)*1.2));'],vdwind:['Vento ↓','o=mix(A,B,ss(0.,-.2,uv.y*.8+.2*rnd(vec2(p.x,0))-(1.-P)*1.2));']}};
const GL_TODAS=Object.assign({},...Object.values(GL_TRANS));
Object.keys(TRANS).forEach(k=>delete TRANS[k]);Object.entries(GL_TODAS).forEach(([k,v])=>TRANS[k]=v[0]);

function motorGL(){const cv=document.createElement('canvas'),gl=cv.getContext('webgl',{preserveDrawingBuffer:true}),progs={};
 const sh=(t,src)=>{const s=gl.createShader(t);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(s),src);return s;};
 const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 const tex=[0,1].map(()=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);[[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_MIN_FILTER,gl.LINEAR]].forEach(([k,v])=>gl.texParameteri(gl.TEXTURE_2D,k,v));return t;});
 function prog(k){if(progs[k])return progs[k];const pr=gl.createProgram();
  gl.attachShader(pr,sh(gl.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'));
  gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,`precision highp float;uniform sampler2D a,b;uniform float P;uniform vec2 R;
  vec4 ta(vec2 q){return texture2D(a,q);}vec4 tb(vec2 q){return texture2D(b,q);}
  float ss(float e0,float e1,float x){float t=clamp((x-e0)/(e1-e0),0.,1.);return t*t*(3.-2.*t);}
  float rnd(vec2 c){return fract(sin(c.x*12.9898+c.y*78.233)*43758.545);}
  bool dentro(float z){return z>=0.&&z<1.;}
  vec4 cinza(vec4 c){return vec4(vec3(dot(c.rgb,vec3(.299,.587,.114))),1);}
  vec4 dz(float x,float y,vec2 q){return (dentro(x)&&dentro(y))?tb(q):ta(q);}
  void main(){vec2 p=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y),uv=p/R;vec4 A=ta(uv),B=tb(uv),o=A;${GL_TODAS[k][1]}gl_FragColor=vec4(o.rgb,1);}`));
  gl.linkProgram(pr);return progs[k]=pr;}
 return {cv,desenhar(k,P,A,B,w,h){if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}gl.viewport(0,0,w,h);const pr=prog(k);gl.useProgram(pr);
  const a=gl.getAttribLocation(pr,'a');gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
  [A,B].forEach((img,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,tex[i]);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);gl.uniform1i(gl.getUniformLocation(pr,i?'b':'a'),i);});
  gl.uniform1f(gl.getUniformLocation(pr,'P'),P);gl.uniform2f(gl.getUniformLocation(pr,'R'),w,h);gl.drawArrays(gl.TRIANGLES,0,3);return cv;}};}
const GLP=motorGL(),GLM=motorGL(),FOTO=[0,1].map(()=>document.createElement('canvas'));
// foto de uma camada como ela aparece na tela (enquadramento, zoom e filtro)
function foto(L,c,cv,w,h){const el=ehImg(c)?L.img:L.v,sw=el.videoWidth||el.naturalWidth,shh=el.videoHeight||el.naturalHeight;
 if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;}if(!sw||(!ehImg(c)&&L.v.readyState<2))return;
 const g=cv.getContext('2d'),q=$('#quadro').clientWidth||1,k=w/q;g.save();g.fillStyle='#000';g.fillRect(0,0,w,h);
 const m=(L.d.style.transform.match(/scale\(([\d.]+)\)/)||[0,1])[1],[ox,oy]=(L.d.style.transformOrigin||'50% 50%').split(' ').map(x=>parseFloat(x)/100);
 g.translate(w*ox,h*oy);g.scale(+m,+m);g.translate(-w*ox,-h*oy);
 let x,y,W,H;if(L.v.style.position==='absolute'&&!ehImg(c)){x=parseFloat(L.v.style.left)*k;y=parseFloat(L.v.style.top)*k;W=parseFloat(L.v.style.width)*k;H=parseFloat(L.v.style.height)*k;}
 else{const e=Math.min(w/sw,h/shh);W=sw*e;H=shh*e;x=(w-W)/2;y=(h-H)/2;}
 if(L.d.style.scale){g.translate(w,0);g.scale(-1,1);}
 g.filter=el.style.filter||'none';g.drawImage(el,x,y,W,H);g.restore();
 if(+L.vin?.style.opacity){const r=g.createRadialGradient(w/2,h/2,h*.3,w/2,h/2,w*.65);r.addColorStop(0,'transparent');r.addColorStop(1,`rgba(0,0,0,${L.vin.style.opacity})`);g.fillStyle=r;g.fillRect(0,0,w,h);}}
function misturar(tipo,p,ant,c){const Q=$('#quadro'),w=Math.min(1280,Math.round(Q.clientWidth*devicePixelRatio))||640,h=Math.round(w*Q.clientHeight/Q.clientWidth)||360,T_=$('#tgl');
 foto(tras,ant,FOTO[0],w,h);foto(frente,c,FOTO[1],w,h);
 if(T_.width!==w||T_.height!==h){T_.width=w;T_.height=h;}
 T_.getContext('2d').drawImage(GLP.desenhar(tipo,1-p,FOTO[0],FOTO[1],w,h),0,0);T_.style.display='block';}

// ---------- cor e efeitos: o mesmo campo vira filtro SVG na prévia e filtro do ffmpeg na exportação ----------
const SVGF=document.createElementNS('http://www.w3.org/2000/svg','svg');SVGF.setAttribute('style','position:absolute;width:0;height:0');document.body.append(SVGF);
const feitos={};
function svgFiltro(id,miolo){if(!feitos[id]){SVGF.insertAdjacentHTML('beforeend',`<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">${miolo}</filter>`);feitos[id]=1;}return `url(#${id})`;}
function filtroCSS(k){if(!k)return '';const b=k.b||0,c=k.c??1,s=k.s??1,t=k.t||0,m=k.m||[1,0,0,0,1,0,0,0,1],g=[1+.18*t,1,1-.18*t];
 const id='f'+[b,c,s,t,...m].join('_').replace(/[^\d_]/g,'n'),a=b+.5-.5*c,f=n=>`<feFunc${n} type="linear" slope="${c}" intercept="${a}"/>`;
 const M=[0,1,2].map(i=>[0,1,2].map(j=>m[i*3+j]*g[i]).join(' ')+' 0 0').join(' ')+' 0 0 0 1 0';
 return svgFiltro(id,`<feComponentTransfer>${f('R')}${f('G')}${f('B')}</feComponentTransfer><feColorMatrix type="saturate" values="${s}"/><feColorMatrix type="matrix" values="${M}"/>`)+(k.h?` hue-rotate(${k.h}deg)`:'');}
const GLITCH=()=>svgFiltro('glitch','<feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="r"/><feOffset in="r" dx="-4" result="r2"/><feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result="g"/><feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result="b"/><feOffset in="b" dx="4" result="b2"/><feBlend in="r2" in2="g" mode="screen" result="rg"/><feBlend in="rg" in2="b2" mode="screen"/>');
const fxCSS=fx=>({negativo:'invert(1)',pixel:'blur(3px)',nitidez:'contrast(1.12)',glitch:fx==='glitch'?GLITCH():''})[fx]||'';
const GRAO="url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)' opacity='.6'/%3E%3C/svg%3E\")";
CAMADAS.forEach(L=>{L.vin=document.createElement('div');L.vin.className='vin';L.grao=document.createElement('div');L.grao.className='grao';L.grao.style.backgroundImage=GRAO;L.d.append(L.vin,L.grao);});
// substitui o vestir() do index: enquadramento + zoom + cor + desfoque + efeito do clipe + efeitos em trecho
vestir=function(L,c,off,s){enquadrar(L,c,off);const z=c.zoom,k=z?z.de+(z.ate-z.de)*Math.min(1,off/dur(c)):1;
 L.d.style.transformOrigin=z?`${z.x*100}% ${z.y*100}%`:'';L.d.style.transform=(s.mover||'')+(z?` scale(${k})`:'');
 const fx=(proj.efeitos||[]).filter(e=>T>=e.t0&&T<=fimFx(e)),df=c.desfoque,q=$('#quadro').clientWidth/1080,nomes=[c.fx,...fx.map(e=>e.fx)];
 L.v.style.filter=L.img.style.filter=[df?`blur(${(df.px||20)*Math.min(1,off/(df.rampa||.6))*L.d.clientWidth/1080}px)`:'',filtroCSS(c.cor),fxCSS(c.fx),
  ...fx.map(e=>[e.desfoque?`blur(${e.desfoque.px*q}px)`:'',filtroCSS(e.cor),fxCSS(e.fx)].join(' '))].join(' ').trim();
 L.d.style.scale=nomes.filter(n=>n==='espelho').length%2?'-1 1':'';
 L.vin.style.opacity=Math.max(c.cor?.v?.35+.5*c.cor.v:0,nomes.includes('vinheta')?.8:0);L.grao.style.display=nomes.includes('granulado')?'block':'none';};
efeitosPrevia=()=>{};
corLigar=function(cl){const base=cl[0].cor||{},ler=()=>{const k={...base,b:+$('#cb').value,c:+$('#cc').value,s:+$('#cs').value,t:+$('#ct').value,h:+$('#ch').value,v:+$('#cv').value};['t','h','v'].forEach(x=>k[x]||delete k[x]);return k;},
  neutro=k=>!k.b&&k.c===1&&k.s===1&&!k.t&&!k.h&&!k.v&&!k.m,aplicar=k=>mudar(()=>cl.forEach(c=>{if(!k||neutro(k))delete c.cor;else c.cor={...k};}));
 ['cb','cc','cs','ct','ch','cv'].forEach(id=>{const e=$('#'+id);e.oninput=()=>{$('#'+id+'v').textContent=(+e.value).toFixed(2);frente.v.style.filter=frente.img.style.filter=filtroCSS(ler());};e.onchange=()=>aplicar(ler());});
 $('#creset').onclick=()=>aplicar(null);
 $('#csal').onclick=()=>{const n=(prompt('Nome do filtro (ex.: Review setup):')||'').trim();if(!n)return;if(FILTRO[n])return alert('Esse nome é de um filtro pronto.');meus[n]=ler();fetch('/api/filtros',{method:'POST',body:JSON.stringify(meus)});desenharLista();};};
corUI=function(cl){const k=cl[0].cor||{},sl=(id,n,min,max,v)=>`<div class="campo"><label>${n}<b id="${id}v">${(+v).toFixed(2)}</b></label><input type="range" min="${min}" max="${max}" step="0.01" value="${v}" id="${id}"></div>`;
 return `<h3>Ajuste de cor${cl.length>1?' ('+cl.length+' clipes)':''}</h3>`+sl('cb','Brilho',-.3,.3,k.b||0)+sl('cc','Contraste',.5,1.5,k.c??1)+sl('cs','Saturação',0,2,k.s??1)+sl('ct','Temperatura',-1,1,k.t||0)+sl('ch','Matiz',-180,180,k.h||0)+sl('cv','Vinheta',0,1,k.v||0)+
  `<div class="campo linha2"><button id="csal">Salvar como filtro</button><button id="creset">Zerar</button></div>`;};

const F=(b,c,s,extra)=>({b,c,s,...extra}),SEPIA=[.39,.77,.19,.35,.69,.17,.27,.53,.13];
const FILTRO={'Original':F(0,1,1),'Vivo':F(.02,1.1,1.35),'Nítido':F(0,1.2,1.1),'Claro':F(.07,1.04,1.08),'Cinema':F(-.03,1.15,.82,{v:.35}),'Teal & laranja':F(0,1.08,1.1,{m:[1.1,0,-.05,0,1,0,-.08,.06,1.08]}),
 'Quente':F(.01,1.03,1.08,{t:.6}),'Frio':F(0,1.04,1,{t:-.6}),'Pôr do sol':F(.02,1.08,1.25,{t:.85,v:.25}),'Noite azul':F(-.07,1.12,.85,{t:-1,v:.45}),'Neon':F(0,1.2,1.6,{h:-10}),'Retrô':F(.04,.88,.75,{t:.45,v:.4}),
 'Desbotado':F(.07,.82,.8),'Sépia':F(0,1,1,{m:SEPIA}),'Preto e branco':F(0,1.1,0),'P&B forte':F(-.02,1.4,0,{v:.45}),'Clima escuro':F(-.12,1.15,.75,{v:.5}),'Pastel':F(.08,.86,1.15),'Matrix':F(-.03,1.15,.9,{m:[.75,0,0,0,1.15,0,0,0,.75]}),'Rosado':F(.02,1.02,1.1,{m:[1.1,0,.03,0,.96,0,.03,0,1.06]})};

Object.keys(EFEITOS).forEach(k=>delete EFEITOS[k]);
Object.assign(EFEITOS,{'Desfoque':{desfoque:{px:20}},'Sonho':{desfoque:{px:8},cor:{b:.06,c:1,s:1.2}},'Vinheta':{fx:'vinheta'},'Granulado':{fx:'granulado'},'Nitidez':{fx:'nitidez'},'Glitch':{fx:'glitch'},'Pixelado':{fx:'pixel'},
 'Espelhar':{fx:'espelho'},'Negativo':{fx:'negativo'},'Preto e branco':{cor:{b:0,c:1.1,s:0}},'Clima escuro':{cor:{b:-.15,c:1.1,s:.7}},'Cores vivas':{cor:{b:.03,c:1.1,s:1.35}},'Áudio abafado':{abafado:true}});

// ---------- estilos de texto e de legenda ----------
FONTES.push('Bahnschrift','Segoe Print','Consolas');
const T_=(nome,o)=>({nome,o:{fonte:'Poppins ExtraBold',borda:'sombra',anim:'fade',cor:'#ffffff',corb:undefined,caixa:undefined,grad:undefined,...o}});
const TEXTOS=[T_('Limpo',{}),T_('Impacto',{fonte:'Impact',borda:'grosso',anim:'pop'}),T_('Amarelo',{fonte:'Arial Black',borda:'grosso',cor:'#ffe14d',anim:'pop'}),T_('Neon rosa',{borda:'brilho',corb:'#ff2d95',anim:'desfoca'}),
 T_('Neon azul',{borda:'brilho',corb:'#22d3ff',anim:'desfoca'}),T_('Caixa preta',{borda:'caixa',caixa:'#000000',anim:'sobe'}),T_('Caixa branca',{borda:'caixa',caixa:'#ffffff',cor:'#111111',anim:'sobe'}),T_('Alerta',{fonte:'Arial Black',borda:'caixa',caixa:'#e5252a',anim:'zoom'}),
 T_('Degradê sol',{borda:'sombra',grad:['#ffd84d','#ff5f6d'],anim:'zoom'}),T_('Degradê gelo',{borda:'sombra',grad:['#7df9ff','#a78bfa'],anim:'lado'}),T_('Digitando',{fonte:'Consolas',borda:'contorno',cor:'#7dffa0',anim:'digita'}),T_('Manuscrito',{fonte:'Segoe Print',borda:'sombra',anim:'sobe'}),
 T_('Elegante',{fonte:'Georgia',borda:'sombra',cor:'#f4e3b5',anim:'desfoca'}),T_('Gamer',{fonte:'Bahnschrift',borda:'grosso',cor:'#b6ff3b',anim:'lado'}),T_('Quadrinho',{fonte:'Comic Sans MS',borda:'grosso',anim:'pop'}),T_('Minimalista',{fonte:'Trebuchet MS',borda:'nenhuma',anim:'fade'})];
const L_=(nome,o)=>({nome,o:{fonte:'Poppins ExtraBold',txt:'#ffffff',cor:'#22d3c5',borda:'',corb:undefined,caixa:undefined,...o}});
const LEGENDAS=[L_('Padrão',{}),L_('Amarelo pop',{fonte:'Arial Black',cor:'#ffe14d'}),L_('Sombra suave',{borda:'sombra',cor:'#ffd84d'}),L_('Brilho',{borda:'brilho',cor:'#ff5fb0'}),L_('Caixa preta',{borda:'caixa',caixa:'#000000',cor:'#ffe14d'}),L_('Caixa branca',{borda:'caixa',caixa:'#ffffff',txt:'#111111',cor:'#d9480f'}),
 L_('Impacto',{fonte:'Impact',cor:'#ff4d4d'}),L_('Verde gamer',{fonte:'Bahnschrift',txt:'#ffffff',cor:'#b6ff3b'}),L_('Amarelo cheio',{fonte:'Arial Black',txt:'#ffe14d',cor:'#ffffff'}),L_('Azul',{corb:'#0b2a6f',cor:'#5cc8ff'}),L_('Discreta',{fonte:'Trebuchet MS',borda:'contorno'}),L_('Sem borda',{borda:'nenhuma'})];
const BORDAS=[['','Grossa'],['sombra','Sombra'],['brilho','Brilho'],['contorno','Fina'],['caixa','Caixa'],['nenhuma','Nenhuma']];
const ANIMS=[['fade','Esmaecer'],['sobe','Subir'],['lado','Deslizar'],['pop','Pop'],['zoom','Zoom'],['desfoca','Desfoque'],['digita','Digitar'],['nenhuma','Nenhuma']];
// CSS de um texto conforme fonte/borda/cores (usado na tela e nos cartões)
function pintarLetras(d,o,texto){const bd=o.borda||'';d.style.fontFamily=`"${o.fonte}",Arial,sans-serif`;d.style.color=texto;
 d.style.webkitTextStroke=bd===''||bd==='grosso'?`.1em ${o.corb||'#000'}`:bd==='contorno'?`.05em ${o.corb||'#000'}`:'0';d.style.paintOrder='stroke fill';
 d.style.textShadow=bd==='sombra'?'0 .08em .25em #000c,0 0 .45em #0008':bd==='brilho'?`0 0 .15em ${o.corb||'#fff'},0 0 .5em ${o.corb||'#fff'},0 .08em .25em #000a`:bd===''||bd==='grosso'?'.05em .05em 0 #0008':'none';}
function vestirTitulo(d,t){const o={...t,fonte:t.fonte||estilo().fonte,borda:t.borda??estilo().borda??''};pintarLetras(d,o,t.cor||'#fff');d.style.fontStyle='normal';d.style.fontWeight=900;d.style.letterSpacing='0';d.style.textTransform='uppercase';
 d.style.animation=t.anim&&t.anim!=='nenhuma'&&t.anim!=='digita'?`t-${t.anim} .5s ease-out both`:'none';
 if(o.borda==='caixa'){d.style.background=t.caixa||'#000';d.style.padding='.08em .3em';}
 if(t.grad){d.querySelectorAll('span').forEach((s,i,l)=>{const h=c=>[1,3,5].map(k=>parseInt(c.slice(k,k+2),16)),a=h(t.grad[0]),b=h(t.grad[1]);s.style.color=`rgb(${a.map((v,k)=>Math.round(v+(b[k]-v)*(l.length>1?i/(l.length-1):.5)))})`;});}
 if(t.anim==='digita'){let k=0;d.querySelectorAll('span').forEach(s=>{const tx=s.textContent;s.textContent='';[...tx].forEach(ch=>{const e=document.createElement('em');e.textContent=ch;e.style.animationDelay=(k++*.06)+'s';s.append(e);});});}}

// ---------- galerias (painel da esquerda) ----------
const esc_=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
function cartao(L,nome,miolo,clique,ativo){const d=document.createElement('button');d.className='cartao'+(ativo?' on':'');d.title=nome;d.innerHTML=`<div class="amostra"></div><span>${esc_(nome)}</span>`;
 d.firstChild.append(miolo);d.onclick=clique;L.append(d);return d;}
const grupo=(L,titulo)=>{L.insertAdjacentHTML('beforeend',`<h4>${titulo}</h4>`);};
function cena(a,b,letra){const c=document.createElement('canvas');c.width=192;c.height=108;const g=c.getContext('2d'),gr=g.createLinearGradient(0,0,192,108);gr.addColorStop(0,a);gr.addColorStop(1,b);g.fillStyle=gr;g.fillRect(0,0,192,108);
 g.fillStyle='#ffffffd0';g.font='800 56px system-ui';g.textAlign='center';g.textBaseline='middle';g.fillText(letra,96,58);return c;}
const CENA_A=cena('#0ea5a0','#173f5f','A'),CENA_B=cena('#f59e0b','#b0235f','B');
function amostraTrans(k){const c=document.createElement('canvas');c.width=192;c.height=108;const g=c.getContext('2d'),p0=k==='fadeblack'||k==='fadewhite'?.25:.5,q=p=>g.drawImage(GLM.desenhar(k,1-p,CENA_A,CENA_B,192,108),0,0);q(p0);
 let anim=0;c.ver=()=>{const t0=performance.now(),f=t=>{q((t-t0)/900%1);anim=requestAnimationFrame(f);};anim=requestAnimationFrame(f);};c.parar=()=>{cancelAnimationFrame(anim);q(p0);};return c;}
const clipeAlvo=()=>typeof sel==='number'&&proj.clipes[sel]?sel:localizar(Math.min(T,total()-.01))?.i??0;
function corteAlvo(){if(String(sel).startsWith('trans:'))return +sel.slice(6);if(typeof sel==='number'&&sel>0)return sel;let m=0,d=1e9;proj.clipes.forEach((c,i)=>{if(i&&Math.abs(inicio(i)-T)<d){d=Math.abs(inicio(i)-T);m=i;}});return m;}
const alvos=()=>{const m=[...marc].filter(k=>typeof k==='number'&&proj.clipes[k]);return (m.length>1?m:[clipeAlvo()]).map(i=>proj.clipes[i]).filter(Boolean);};
function gradeTrans(L,i){const c=proj.clipes[i];for(const [g,itens] of Object.entries(GL_TRANS)){grupo(L,g);
  for(const [k,[n]] of Object.entries(itens)){const a=amostraTrans(k),d=cartao(L,n,a,()=>{if(!i)return alert('Coloque pelo menos dois clipes.');const du=c.trans?.dur||.6;sel='trans:'+i;marc.clear();mudar(()=>c.trans={tipo:k,dur:du});verTrans(i);},c?.trans?.tipo===k);d.onpointerenter=a.ver;d.onpointerleave=a.parar;}}}
function miniatura(filtro,vin,grao){const d=document.createElement('div'),c=proj.clipes[clipeAlvo()];d.className='mini';
 const im=document.createElement('img');im.loading='lazy';im.src=c?(ehImg(c)?'/midia/imagem/'+encodeURIComponent(c.arquivo):`/api/miniatura?arquivo=${encodeURIComponent(c.arquivo)}&t=${(c.ini+Math.min(1,(c.fim-c.ini)/2)).toFixed(1)}`):CENA_A.toDataURL();im.style.filter=filtro;d.append(im);
 if(vin)d.insertAdjacentHTML('beforeend','<div class="vin" style="opacity:.8"></div>');if(grao){d.insertAdjacentHTML('beforeend','<div class="grao" style="display:block"></div>');d.lastChild.style.backgroundImage=GRAO;}return d;}
function amostraTexto(o,texto,destaque){const d=document.createElement('div');d.className='amostra-txt';pintarLetras(d,o,o.cor&&!destaque?o.cor:o.txt||'#fff');const s=document.createElement('span');
 if(o.borda==='caixa'){s.style.background=o.caixa||'#000';s.style.padding='0 .25em';}
 if(destaque){s.innerHTML=`SUA <b style="color:${o.cor}">LEGENDA</b>`;}else s.textContent=texto;
 if(o.grad){s.style.background=`linear-gradient(90deg,${o.grad})`;s.style.backgroundClip=s.style.webkitBackgroundClip='text';s.style.color='transparent';d.style.textShadow='none';d.style.filter='drop-shadow(0 1px 3px #000c)';}d.append(s);return d;}
const textoSel=()=>String(sel).startsWith('txt:')&&proj.textos?.[+sel.slice(4)]?.tipo==='titulo'?proj.textos[+sel.slice(4)]:null;
function gradeTexto(L){const t=textoSel();TEXTOS.forEach(p=>cartao(L,p.nome,amostraTexto(p.o,'Título'),()=>{const at=textoSel();if(at)mudar(()=>{Object.entries(p.o).forEach(([k,v])=>v===undefined?delete at[k]:at[k]=v);});else{pausar();novoTexto({...JSON.parse(JSON.stringify(p.o)),y:.4,tam:6});abaDir='props';}},
  t&&t.fonte===p.o.fonte&&t.borda===p.o.borda&&t.cor===p.o.cor&&String(t.grad)===String(p.o.grad)));}
function gradeLegenda(L){const e=estilo();LEGENDAS.forEach(p=>cartao(L,p.nome,amostraTexto(p.o,'',true),()=>mudar(()=>{proj.legendas=true;const n={...estilo(),...p.o};Object.keys(n).forEach(k=>n[k]===undefined&&delete n[k]);proj.legendaEstilo=n;}),
  e.fonte===p.o.fonte&&(e.borda||'')===p.o.borda&&(e.txt||'#ffffff')===p.o.txt&&e.cor===p.o.cor));}

const listaOriginal=desenharLista;
desenharLista=function(){const L=$('#lista'),rol=L.dataset.aba===aba?L.scrollTop:0;L.dataset.aba=aba;L.classList.toggle('galeria',!['video','imagem','musica'].includes(aba));
 if(['video','imagem','musica'].includes(aba)){listaOriginal();L.scrollTop=rol;return;}
 L.innerHTML='';const dica=t=>L.insertAdjacentHTML('beforeend',`<p class="dica">${t}</p>`),botao=(t,fn)=>{const b=document.createElement('button');b.className='largo';b.textContent=t;b.onclick=fn;L.append(b);};
 if(aba==='trans'){const i=corteAlvo(),c=proj.clipes[i];dica(i?`Corte entre os clipes <b>${i}</b> e <b>${i+1}</b>. Passe o mouse para ver; clique para aplicar.`:'Coloque dois clipes para usar transições.');
  if(c?.trans){botao('Aplicar em todos os cortes',()=>mudar(()=>proj.clipes.forEach((x,j)=>{if(j)x.trans={...c.trans};})));botao('Tirar (corte seco)',()=>mudar(()=>delete c.trans));}gradeTrans(L,i);}
 else if(aba==='filtro'){const cl=alvos();dica(cl.length>1?`Aplica nos <b>${cl.length}</b> clipes marcados.`:`Aplica no clipe <b>${clipeAlvo()+1}</b>.`);botao('Aplicar o deste clipe em todos',()=>mudar(()=>{const k=proj.clipes[clipeAlvo()]?.cor;proj.clipes.forEach(c=>k?c.cor={...k}:delete c.cor);}));
  const por=(n,k)=>cartao(L,n,miniatura(filtroCSS(k),k.v),()=>mudar(()=>alvos().forEach(c=>n==='Original'?delete c.cor:c.cor={...k})),JSON.stringify(cl[0]?.cor||FILTRO.Original)===JSON.stringify(k));
  grupo(L,'Filtros');Object.entries(FILTRO).forEach(([n,k])=>por(n,k));if(Object.keys(meus).length){grupo(L,'Meus filtros');Object.entries(meus).forEach(([n,k])=>{const d=por(n,k);d.title=n+' (botão direito apaga)';d.oncontextmenu=e=>{e.preventDefault();if(confirm('Apagar o filtro "'+n+'"?')){delete meus[n];fetch('/api/filtros',{method:'POST',body:JSON.stringify(meus)});desenharLista();}};});}}
 else if(aba==='efeito'){L.insertAdjacentHTML('beforeend',`<div class="chips" id="fxalvo">${[['trecho','3 s na agulha'],['clipe','Este clipe'],['todo','Vídeo todo']].map(([v,n])=>`<button data-v="${v}" class="${v===alvoFx?'on':''}">${n}</button>`).join('')}</div>`);
  L.querySelectorAll('#fxalvo button').forEach(b=>b.onclick=()=>{alvoFx=b.dataset.v;desenharLista();});
  Object.entries(EFEITOS).forEach(([n,e])=>cartao(L,n,miniatura([e.desfoque?`blur(${e.desfoque.px/8}px)`:'',filtroCSS(e.cor),fxCSS(e.fx),e.fx==='espelho'?'':''].join(' '),e.fx==='vinheta',e.fx==='granulado'),()=>{
   let t0=0,t1=null;if(alvoFx==='clipe'){t0=inicio(clipeAlvo());t1=t0+dur(proj.clipes[clipeAlvo()]);}else if(alvoFx==='trecho'){t0=Math.min(T,Math.max(0,total()-.3));t1=Math.min(t0+3,total());}
   mudar(()=>{(proj.efeitos??=[]).push({nome:n,t0:+t0.toFixed(3),t1:t1&&+t1.toFixed(3),...JSON.parse(JSON.stringify(e))});sel='fx:'+(proj.efeitos.length-1);marc.clear();});}));}
 else if(aba==='texto'){dica(textoSel()?'Clique num estilo para aplicar no texto selecionado.':'Clique num estilo para criar um texto na agulha.');if(textoSel())botao('+ Novo texto',()=>{sel=null;desenhar();});gradeTexto(L);}
 else{L.insertAdjacentHTML('beforeend',`<label class="chave-liga"><input type="checkbox" id="lliga" ${proj.legendas?'checked':''}> Legenda automática ligada</label>`);$('#lliga').onchange=e=>mudar(()=>proj.legendas=e.target.checked);
  botao('Ajustar fonte, cores e posição',()=>{marc=new Set();sel='legendas';abaDir='props';desenhar();});gradeLegenda(L);}
 L.scrollTop=rol;};
document.querySelectorAll('#rail button').forEach(b=>b.addEventListener('click',()=>{if(aba==='legenda'&&proj.clipes.length){marc=new Set();sel='legendas';abaDir='props';desenhar();}}));

// ---------- painel da direita ----------
const chips=(campo,lista,atual)=>`<div class="chips" data-c="${campo}">${lista.map(([v,n])=>`<button data-v="${v}" class="${v===atual?'on':''}" ${campo==='fonte'?`style="font-family:'${v}'"`:''}>${n}</button>`).join('')}</div>`;
const CORES=['#ffffff','#111111','#ffe14d','#ff9f1c','#e5252a','#ff2d95','#a78bfa','#22d3ff','#22d3c5','#b6ff3b'];
const cores=(campo,rotulo,atual)=>`<div class="campo"><label>${rotulo}</label><div class="cores" data-c="${campo}">${CORES.map(c=>`<button data-v="${c}" style="background:${c}" class="${c===atual?.toLowerCase()?'on':''}"></button>`).join('')}<input type="color" value="${atual||'#ffffff'}" title="Outra cor"></div></div>`;
const barra=(id,n,min,max,passo,v)=>`<div class="campo"><label>${n}<b id="${id}v">${v}</b></label><input type="range" id="${id}" min="${min}" max="${max}" step="${passo}" value="${v}"></div>`;
function ligarChips(B,fn){B.querySelectorAll('.chips[data-c] button,.cores[data-c] button').forEach(b=>b.onclick=()=>fn(b.parentNode.dataset.c,b.dataset.v));B.querySelectorAll('.cores input').forEach(i=>i.onchange=()=>fn(i.parentNode.dataset.c,i.value));}
function painelLegenda(B){const e=estilo(),y=proj.legendaY??.78;
 B.innerHTML=`<h3>Legendas</h3><label class="chave-liga"><input type="checkbox" id="mleg" ${proj.legendas?'checked':''}> Legenda automática</label><h3>Modelos</h3><div class="grade" id="pmod"></div>
 <h3>Exibição</h3>${chips('modo',[['','Frase com destaque'],['palavra','Uma palavra'],['fixa','Frase fixa']],e.modo||'')}
 <h3>Fonte</h3>${chips('fonte',FONTES.map(f=>[f,f.replace(' ExtraBold','')]),e.fonte)}
 <h3>Tamanho e posição</h3>${barra('mtam','Tamanho',1.5,10,.25,e.tam)}${barra('mpos','Altura (do topo)',.15,.95,.01,+y.toFixed(2))}
 <h3>Borda</h3>${chips('borda',BORDAS,e.borda||'')}
 <h3>Cores</h3>${cores('txt','Texto',e.txt||'#ffffff')}${cores('cor','Palavra falada',e.cor)}${e.borda==='caixa'?cores('caixa','Caixa',e.caixa||'#000000'):cores('corb','Contorno',e.corb||'#000000')}`;
 gradeLegenda($('#pmod'));
 const est=(k,v)=>mudar(()=>proj.legendaEstilo={...estilo(),[k]:v});ligarChips(B,est);
 $('#mleg').onchange=ev=>mudar(()=>proj.legendas=ev.target.checked);
 $('#mtam').oninput=ev=>{$('#mtamv').textContent=ev.target.value;$('#legenda').style.fontSize=ev.target.value+'cqw';};$('#mtam').onchange=ev=>est('tam',+ev.target.value);
 $('#mpos').oninput=ev=>{$('#mposv').textContent=ev.target.value;$('#legenda').style.bottom=(1-ev.target.value)*100+'%';};$('#mpos').onchange=ev=>mudar(()=>proj.legendaY=+ev.target.value);}
const massaOriginal=desenharMassa;
desenharMassa=function(B){const soLeg=sel==='legendas'||[...marc].every(k=>String(k).startsWith('leg:'));if(!soLeg)return massaOriginal(B);painelLegenda(B);
 if(sel!=='legendas'){B.insertAdjacentHTML('beforeend',`<button id="mapagar">Apagar ${marc.size} selecionada(s)</button>`);$('#mapagar').onclick=apagar;}
 else{B.insertAdjacentHTML('beforeend','<button id="mnovo">+ Novo texto na agulha</button>');$('#mnovo').onclick=()=>novoTexto();}};
const textoOriginal=painelTexto;
painelTexto=function(B,t){if(t.tipo!=='titulo')return textoOriginal(B,t);
 B.innerHTML=`<h3>Texto</h3><div class="campo"><textarea id="tx">${esc_(t.texto)}</textarea></div><div class="campo"><input id="tsub" placeholder="Linha menor (opcional)" value="${esc_(t.sub)}"></div>
 <h3>Modelos</h3><div class="grade" id="pmod"></div>
 <h3>Animação de entrada</h3>${chips('anim',ANIMS,t.anim||'')}
 <h3>Fonte</h3>${chips('fonte',FONTES.map(f=>[f,f.replace(' ExtraBold','')]),t.fonte)}
 <h3>Borda</h3>${chips('borda',BORDAS,t.borda||'')}
 <h3>Cores</h3>${cores('cor','Texto',t.cor||'#ffffff')}${t.borda==='caixa'?cores('caixa','Caixa',t.caixa||'#000000'):cores('corb',t.borda==='brilho'?'Brilho':'Contorno',t.corb||(t.borda==='brilho'?'#ffffff':'#000000'))}
 <label class="chave-liga"><input type="checkbox" id="tgon" ${t.grad?'checked':''}> Degradê nas letras</label><div class="campo linha2"><input type="color" id="tg0" value="${t.grad?.[0]||'#F472B6'}"><input type="color" id="tg1" value="${t.grad?.[1]||'#A78BFA'}"></div>
 <h3>Tamanho, posição e tempo</h3>${barra('ttam','Tamanho',1.5,20,.25,t.tam||6.2)}${barra('ty','Altura (do topo)',0,.95,.01,t.y??.84)}
 <div class="campo linha2"><div><label>Entra (s)</label><input type="number" step="0.1" id="t0" value="${t.t0}"></div><div><label>Sai (s)</label><input type="number" step="0.1" id="t1" value="${t.t1}"></div></div>
 <div class="campo linha2"><button id="tnovo">+ Novo texto</button><button id="tapagar">Apagar texto</button></div>`;
 gradeTexto($('#pmod'));ligarChips(B,(k,v)=>mudar(()=>t[k]=v));
 const por=(id,fn)=>$('#'+id).onchange=e=>mudar(()=>fn(e.target.value));
 por('tx',v=>t.texto=v);por('tsub',v=>v?t.sub=v:delete t.sub);por('t0',v=>t.t0=Math.max(0,Math.min(+v,t.t1-.2)));por('t1',v=>t.t1=Math.max(+v,t.t0+.2));por('ttam',v=>t.tam=+v);por('ty',v=>t.y=+v);
 const gr=()=>t.grad=[$('#tg0').value,$('#tg1').value];$('#tgon').onchange=e=>mudar(()=>e.target.checked?gr():delete t.grad);['tg0','tg1'].forEach(id=>$('#'+id).onchange=()=>mudar(gr));
 $('#tnovo').onclick=()=>novoTexto();$('#tapagar').onclick=apagar;};
painelTrans=function(B,i){const c=proj.clipes[i],t=c.trans,d=t?.dur||.6;
 B.innerHTML=`<h3>Transição · corte ${i} → ${i+1}</h3><p class="dica">${t?`<b>${TRANS[t.tipo]||t.tipo}</b>`:'Corte seco.'} Escolha na aba <b>Transições</b>, à esquerda.</p>${barra('td','Duração (s)',.2,2,.1,d)}
 <div class="campo linha2"><button id="tver">▶ Ver de novo</button><button id="tsec">Corte seco</button></div><button id="ttodos" class="largo">Aplicar em todos os cortes</button>`;
 if(aba!=='trans')$('#rail [data-aba=trans]').click();
 $('#td').oninput=e=>$('#tdv').textContent=e.target.value;$('#td').onchange=e=>{if(c.trans){mudar(()=>c.trans.dur=+e.target.value);verTrans(i);}};
 $('#tver').onclick=()=>verTrans(i);$('#tsec').onclick=()=>mudar(()=>delete c.trans);
 $('#ttodos').onclick=()=>mudar(()=>proj.clipes.forEach((x,j)=>{if(j)c.trans?x.trans={...c.trans}:delete x.trans;}));};

// cada título vira uma seção recolhível; a barra deslizante mostra quanto está preenchida
const fechadas=new Set(JSON.parse(localStorage.secoes||'["Efeitos","Só deste clipe"]'));
const encher=e=>e.style.setProperty('--p',(e.value-e.min)/((e.max||100)-e.min)*100+'%');
document.addEventListener('input',e=>e.target.type==='range'&&encher(e.target));
const propsOriginal=desenharProps;
desenharProps=function(){const B=$('#corpo'),rol=B.scrollTop;propsOriginal();
 if(abaDir==='props'){let s=null;[...B.childNodes].forEach(n=>{if(n.tagName==='H3'){const nome=n.firstChild.textContent.replace(/[(·:].*/,'').trim();s=document.createElement('section');s.className=fechadas.has(nome)?'fechada':'';B.insertBefore(s,n);
    n.onclick=()=>{const p=n.parentNode;p.classList.toggle('fechada');p.classList.contains('fechada')?fechadas.add(nome):fechadas.delete(nome);localStorage.secoes=JSON.stringify([...fechadas]);};}
   if(s)s.append(n);});}
 B.querySelectorAll('input[type=range]').forEach(encher);B.scrollTop=rol;};
