import {KokoroTTS} from "kokoro-js";
import {env,StyleTextToSpeech2Model,AutoTokenizer} from "@huggingface/transformers";
import fs from "node:fs";
import path from "node:path";
env.allowRemoteModels=false;
env.localModelPath=path.dirname(process.argv[1])+path.sep;
const [folder,voice]=process.argv.slice(2);
const model=new KokoroTTS(await StyleTextToSpeech2Model.from_pretrained("model",{dtype:"q8",device:"cpu",session_options:{intraOpNumThreads:3,interOpNumThreads:1}}),await AutoTokenizer.from_pretrained("model"));
const lines=fs.readFileSync(path.join(folder,"lines.txt"),"utf8").trim().split(/\r?\n/);
for(const [i,line] of lines.entries()){
 const speech=await model.generate(line,{voice,speed:1.04});
 await speech.save(path.join(folder,i+".wav"));
}
