// Infix grammar compiled to straight-line operations. No dynamic code, property access or ambient names.
import {requireInput as need} from './schema.mjs'
export const unary=['sqrt','ln','exp','sin','cos','tan','atan','sinh','cosh']
export function expression(source,variables=[],functions=[],constants=[]){
 const tokens=[]
 let i=0
 while(i<source.length){
  const t=/\s+|(?:\d+\.?\d*|\.\d+)|[a-z]+|[+*/()^-]/y
  t.lastIndex=i
  const s=t.exec(source)?.[0]
  need(s!==undefined,'Unexpected character at position '+(i+1))
  if(s.trim())tokens.push(s)
  i+=s.length
 }
 need(tokens.length>0&&tokens.length<=240,'Use between 1 and 240 expression tokens')
 let p=0
 const program=[],peek=()=>tokens[p],next=()=>tokens[p++]
 const emit=(op,a,b)=>{program.push({op,a,b});return program.length-1}
 function primary(depth){
  need(depth<=32,'Reduce expression nesting')
  let token=next()
  need(token!==undefined,'Expected a number or parenthesized expression')
  if(token==='('){
   const a=add(depth+1)
   need(next()===')','Missing closing parenthesis')
   return a
  }
  if(variables.includes(token))return emit('variable',token)
  if(constants.includes(token))return emit('constant',token)
  if(functions.includes(token)){
   need(next()==='(','Use parentheses after '+token)
   const a=add(depth+1)
   need(next()===')','Missing function parenthesis')
   return emit(token,a)
  }
  need(/^[\d.]+$/.test(token)&&token.length<=32,'Expected a decimal of at most 32 characters or a supported variable')
  if(token[0]==='.')token='0'+token
  return emit('decimal',token)
 }
 function signed(depth){
  let negative=false
  while(peek()==='-'||peek()==='+')if(next()==='-')negative=!negative
  let a=primary(depth)
  if(peek()==='^'){
   p++
   const sign=peek()==='-'?(p++,-1):peek()==='+'?(p++,1):1
   const exponent=next()
   need(/^\d{1,2}$/.test(exponent)&&+exponent<=24,'Use an integer exponent from -24 through 24')
   a=emit('^',a,sign*Number(exponent))
  }
  return negative?emit('neg',a):a
 }
 function product(depth){
  let a=signed(depth)
  while(peek()==='*'||peek()==='/'){
   const op=next(),b=signed(depth)
   a=emit(op,a,b)
  }
  return a
 }
 function add(depth){
  let a=product(depth)
  while(peek()==='+'||peek()==='-'){
   const op=next(),b=product(depth)
   a=emit(op,a,b)
  }
  return a
 }
 const root=add(0)
 need(p===tokens.length&&root===program.length-1,'Unexpected tokens. Use * between factors, for example 2*x')
 return program
}
export function evaluate(program,ops){
 const values=[]
 for(const {op,a,b} of program){
  const x=typeof a==='number'?values[a]:a
  const y=op==='^'?b:values[b]
  values.push(ops(op,x,y))
 }
 return values.at(-1)
}
