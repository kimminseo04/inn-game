// Run local-only via node start.cjs, then keep this window open. Fixed origin preserves saves.
const http=require('node:http'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const root=__dirname, host='127.0.0.1',port=42842;
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.json':'application/json','.glb':'model/gltf-binary','.wasm':'application/wasm','.png':'image/png','.jpg':'image/jpeg','.txt':'text/plain; charset=utf-8'};
const server=http.createServer((req,res)=>{
 if(!['GET','HEAD'].includes(req.method)){res.writeHead(405).end();return}
 let name;try{name=decodeURIComponent(new URL(req.url,'http://'+host).pathname)}catch{res.writeHead(400).end();return}
 if(name==='/')name='/index.html';
 const file=path.resolve(root,'.'+name);
 if(!file.startsWith(root+path.sep)){res.writeHead(403).end();return}
 fs.stat(file,(err,st)=>{if(err||!st.isFile()){res.writeHead(404).end();return}
 res.writeHead(200,{'Content-Type':mime[path.extname(file)]||'application/octet-stream','Content-Length':st.size,'Cache-Control':'no-cache'});
 if(req.method==='HEAD')res.end();else fs.createReadStream(file).pipe(res);
 });
});
server.on('error',err=>{console.error('Cannot start on port '+port+'. Close the existing game server and retry. '+err.message);process.exitCode=1});
const url='http://'+host+':'+port;
server.listen(port,host,()=>{console.log('Game URL: '+url+' (keep server window open; Ctrl+C to end.)');if(process.platform==='win32')cp.spawn('cmd.exe',['/d','/c','start','',url],{windowsHide:true,stdio:'ignore'});});
