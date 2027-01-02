import {escape,requireInput as need} from './schema.mjs'
export function clean(text){
 need(!/[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]/u.test(text),'Remove unsupported control characters or malformed Unicode before exporting')
 return text
}
export const xml=s=>escape(clean(String(s)))
