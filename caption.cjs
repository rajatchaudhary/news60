const {createCanvas,loadImage,GlobalFonts}=require('@napi-rs/canvas');
const fs=require('fs');
if (process.platform === 'win32') GlobalFonts.registerFromPath('C:/Windows/Fonts/Nirmala.ttc','Nirmala');
(async()=>{
 const [file,words,color]=process.argv.slice(2);
 const sports=process.argv[5]==='sports'; const ctx=createCanvas(sports?1080:720,sports?1920:1280).getContext('2d');
 ctx.drawImage(await loadImage(file),0,0);
 ctx.fillStyle=color;
 ctx.textBaseline="middle";
 for(let size=60;size>=16;size--){
   ctx.font='bold '+size+'px "Nirmala", "Nirmala UI", "Kohinoor Devanagari", "Devanagari Sangam MN", Arial';
   const lines=[''];
   for(const word of words.split(' ')){
     const next=(lines.at(-1)+' '+word).trim();
     if(ctx.measureText(next).width>(sports?839:585)) lines.push(word);
     else lines[lines.length-1]=next;
   }
   if(lines.length*size*1.42>(sports?500:680))continue;
   lines.forEach((line,i)=>ctx.fillText(line,sports?78:52,(sports?1280:620)+(i-(lines.length-1)/2)*size*1.42,sports?839:585));
   fs.writeFileSync(file,ctx.canvas.toBuffer('image/png'));return;
 }
 throw Error("Shorten this caption");
})();
