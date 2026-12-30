/* Private single-calculation transport. The command accepts one frame and no paths. */
import "./core.js";
import "./process.js";
import "./numeric.js";
import "./instrument.js";
import "./response.js";
import {stdin,stdout,argv} from "node:process";

try {
  if (argv.length === 3 && argv[2] === "manifest") {
    stdout.write(JSON.stringify(PocketLab.list())+"\n");
  } else {
    PocketLab.need(argv.length===2);
    const chunks=[];
    let bytes=0;
    for await(const part of stdin) {
      bytes+=part.length;
      PocketLab.need(bytes<=530000,"Input exceeds the byte limit.");
      chunks.push(part);
    }
    const input=new TextDecoder("utf-8",{fatal:true}).decode(Buffer.concat(chunks));
    const frame=PocketLab.readJSON(input,530000);
    PocketLab.need(PocketLab.keys(frame,["route","args"]));
    const result=PocketLab.run(frame.route,frame.args);
    stdout.write(JSON.stringify({status:"OK",route:frame.route,result})+"\n");
  }
} catch (error) {
  stdout.write(JSON.stringify({status:"REFUSED",reason:error instanceof PocketLab.Invalid ?
    error.message : "Invalid request or local calculation failed."})+"\n");
  process.exitCode=3;
}
