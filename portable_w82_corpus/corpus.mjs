class ExecRefused extends Error {}
const EXEC_ROUTE_DESCRIPTIONS=Object.create(null);
// Pure lexical retrieval. Offsets are Unicode code points in the supplied source.
const pocketCorpus = (() => {
  const fields = {
    bm25: "documents query limit", tfidf_cosine: "documents query limit",
    boolean_filter: "documents include_all include_any exclude",
    phrase_concordance: "documents query radius limit", minimum_cover: "documents query limit",
    sentence_evidence: "documents query ranking limit", verify_excerpts: "documents passages",
    context_budget: "documents passages budget", token_windows: "documents window overlap limit",
    duplicate_clusters: "documents threshold", rank_fusion: "rankings k limit",
    evaluate_ranking: "ranking judgments k", collocations: "documents minimum_count limit",
    feedback_terms: "documents query seeds limit", term_statistics: "documents query",
  };
  function requireValue(condition, detail) {
    if (!condition) throw new ExecRefused(detail);
  }
  function shape(object, keys) {
    requireValue(object && typeof object === "object" && !Array.isArray(object) &&
      Object.keys(object).length === keys.length && keys.every(k => Object.hasOwn(object, k)),
      "Invalid corpus input fields");
  }
  function array(value, max, min = 0) {
    requireValue(Array.isArray(value) && value.length >= min && value.length <= max, "Invalid array size");
  }
  function number(value, low, high, integral = true) {
    requireValue(Number.isFinite(value) && value >= low && value <= high &&
      (!integral || Number.isSafeInteger(value)), "Invalid numeric argument");
  }
  function string(value, max, min = 0) {
    requireValue(typeof value === "string" && value.length <= 2*max && !/[\uD800-\uDFFF]/u.test(value), "Invalid string");
    const length = [...value].length;
    requireValue(length >= min && length <= max, "Invalid string length");
  }
  function ids(list) {
    requireValue(list.every(k => typeof k === "string" && /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$/.test(k)
      && !/[^A-Za-z0-9_.:-]/.test(k)) && new Set(list).size === list.length, "Invalid or duplicate document ID");
  }
  function validate(op, a) {
    requireValue(Object.hasOwn(fields, op), "Unknown corpus operation");
    shape(a, fields[op].split(" "));
    requireValue(new TextEncoder().encode(JSON.stringify(a)).length <= 32768, "Input exceeds bound");
    if (Object.hasOwn(a, "documents")) {
      array(a.documents, 64, 1);
      for (const doc of a.documents) { shape(doc, ["id", "text"]); string(doc.text, 8000); }
      ids(a.documents.map(d => d.id));
    }
    if (Object.hasOwn(a, "rankings")) {
      array(a.rankings, 8, 1);
      for (const r of a.rankings) { array(r, 128); ids(r); }
    }
    if (Object.hasOwn(a, "ranking")) { array(a.ranking, 128); ids(a.ranking); }
    if (Object.hasOwn(a, "seeds")) { array(a.seeds, 32, 1); ids(a.seeds); }
    if (Object.hasOwn(a, "judgments")) {
      array(a.judgments, 128);
      for (const j of a.judgments) { shape(j, ["id", "grade"]); number(j.grade, 0, 4); }
      ids(a.judgments.map(j => j.id));
    }
    if (Object.hasOwn(a, "passages")) {
      array(a.passages, 64);
      for (const p of a.passages) {
        shape(p, ["id", "start", "end", "quote"]); ids([p.id]); string(p.quote, 8000, 1);
        number(p.start, 0, 8000); number(p.end, 0, 8000);
      }
    }
    for (const key of ["query", "include_all", "include_any", "exclude"]) {
      if (Object.hasOwn(a, key)) string(a[key], 256, key === "query" ? 1 : 0);
    }
    const bounds = {limit: [1,64], k: [1,200], window: [1,256], overlap: [0,255],
      budget: [1,8000], radius: [0,32], minimum_count: [1,1000], threshold: [0.01,1,false]};
    for (const [key, range] of Object.entries(bounds)) {
      if (Object.hasOwn(a, key)) number(a[key], ...range);
    }
  }
  function lex(text) {
    // Translate the regexp UTF-16 indices in one pass for portable source spans.
    const tokens = [];
    let offset = 0;
    let cursor = 0;
    for (const match of text.matchAll(/[\p{L}\p{N}][\p{L}\p{M}\p{N}]*/gu)) {
      offset += [...text.slice(cursor, match.index)].length;
      const end = offset + [...match[0]].length;
      tokens.push({term: match[0].normalize("NFKC").toLowerCase(), start: offset, end});
      cursor = match.index + match[0].length;
      offset = end;
    }
    return tokens;
  }
  const terms = text => lex(text).map(t => t.term);
  const quantize = x => Math.floor(x * 1e9 + 0.5) / 1e9;
  function compare(a, b) {
    // Python orders strings by code point. JS default ordering uses UTF-16 units.
    const ac = [...a], bc = [...b];
    for (let i = 0; i < Math.min(ac.length, bc.length); i++) {
      const diff = ac[i].codePointAt(0) - bc[i].codePointAt(0);
      if (diff) return diff;
    }
    return ac.length - bc.length;
  }
  function add(map, key, value = 1) { map.set(key, (map.get(key) || 0) + value); }
  function frequencies(words) {
    const counts = new Map();
    for (const w of words) add(counts, w);
    return counts;
  }
  function scoreRows(scores, limit) {
    const rows = [...scores].filter(([, s]) => s > 0).map(([id,s]) => ({id, score: quantize(s)}));
    rows.sort((a,b) => b.score - a.score || compare(a.id,b.id));
    return {ranking: rows.slice(0,limit).map(r => r.id), scores: rows.slice(0,limit), total_matches: rows.length};
  }
  function rankDocs(op, docs, query, limit) {
    const corpus = [...docs].map(([id,text]) => {
      const words = terms(text);
      return {id, count: frequencies(words), length: words.length};
    });
    const n = docs.size;
    const df = new Map();
    for (const {count} of corpus) for (const t of count.keys()) add(df,t);
    const avg = corpus.reduce((sum,d) => sum+d.length,0) / n;
    const qcount = frequencies(query);
    const weight = (t,c) => (1+Math.log(c)) * (1+Math.log((n+1)/((df.get(t)||0)+1)));
    const qvec = new Map([...qcount].map(([t,c]) => [t,weight(t,c)]));
    const qnorm = Math.sqrt([...qvec.values()].reduce((sum,w) => sum+w*w,0));
    const scores = new Map();
    for (const {id, count, length} of corpus) {
      let score = 0;
      if (op === "bm25") {
        for (const t of qcount.keys()) {
          const f = count.get(t);
          if (f) score += Math.log1p((n-df.get(t)+0.5)/(df.get(t)+0.5)) * f * 2.2 /
            (f+1.2*(0.25+0.75*length/avg));
        }
      } else {
        let norm = 0;
        for (const [t,c] of count) {
          const w = weight(t,c);
          score += w * (qvec.get(t)||0);
          norm += w*w;
        }
        score = norm ? score / (qnorm*Math.sqrt(norm)) : 0;
      }
      scores.set(id,score);
    }
    return scoreRows(scores,limit);
  }
  function phraseHits(docs, query, radius, limit) {
    const hits = [];
    let total = 0;
    for (const [id,text] of docs) {
      const tokens = lex(text), chars = [...text];
      for (let i = 0; i <= tokens.length-query.length; i++) {
        if (!query.every((t,j) => t === tokens[i+j].term)) continue;
        total++;
        if (hits.length === limit) continue;
        const j = i+query.length-1, start = tokens[i].start, end = tokens[j].end;
        hits.push({id,start,end,quote: chars.slice(start,end).join(""),
          left: chars.slice(tokens[Math.max(0,i-radius)].start,start).join(""),
          right: chars.slice(end,tokens[Math.min(tokens.length-1,j+radius)].end).join("")});
      }
    }
    return {hits,total_hits: total};
  }
  function shortestSpans(docs, query, limit) {
    const needed = frequencies(query), rows = [];
    for (const [id,text] of docs) {
      const tokens = lex(text), active = new Map();
      let found = 0, left = 0, best;
      for (let right = 0; right < tokens.length; right++) {
        const {term,end} = tokens[right];
        if (needed.has(term)) {
          add(active,term);
          if (active.get(term) <= needed.get(term)) found++;
        }
        while (found === query.length) {
          const {term: old,start} = tokens[left], width = right-left+1;
          if (!best || width < best.tokens) best = {id,start,end,tokens: width};
          if (needed.has(old)) {
            add(active,old,-1);
            if (active.get(old) < needed.get(old)) found--;
          }
          left++;
        }
      }
      if (best) rows.push({...best,quote: [...text].slice(best.start,best.end).join("")});
    }
    rows.sort((a,b) => a.tokens-b.tokens || compare(a.id,b.id));
    return {spans: rows.slice(0,limit),matching_documents: rows.length};
  }
  function sentenceEvidence(docs, query, ranking, limit) {
    const rows = [], qset = new Set(query);
    for (const [rank,id] of ranking.entries()) {
      requireValue(docs.has(id),"Ranking references an unknown document");
      const text = docs.get(id);
      let offset = 0, cursor = 0;
      for (const m of text.matchAll(/[^.!?\r\n]+[.!?]*/g)) {
        offset += [...text.slice(cursor,m.index)].length;
        const raw = m[0], lead = raw.match(/^[ \t\v\f]*/)[0].length;
        const quote = raw.replace(/^[ \t\v\f]+|[ \t\v\f]+$/g,"");
        const start = offset + lead;
        const matched = [...new Set(terms(quote))].filter(t => qset.has(t)).length;
        if (matched) rows.push({matched,rank,passage:{id,start,end:start+[...quote].length,quote}});
        offset += [...raw].length; cursor = m.index+raw.length;
      }
    }
    rows.sort((a,b) => b.matched-a.matched || a.rank-b.rank || a.passage.start-b.passage.start);
    return {passages: rows.slice(0,limit).map(r=>r.passage),total_candidates: rows.length};
  }
  function excerptResults(op, docs, passages, budget) {
    const checks = [], selected = [], skipped = [], seen = new Set();
    let used = 0;
    for (const [index,p] of passages.entries()) {
      const text = [...(docs.get(p.id) || "")];
      const valid = docs.has(p.id) && p.start < p.end && p.end <= text.length &&
        text.slice(p.start,p.end).join("") === p.quote;
      checks.push({index,valid});
      if (op === "context_budget") {
        requireValue(valid, "Passage does not match its source and offsets");
        const key = JSON.stringify([p.id,p.start,p.end]), length = p.end-p.start;
        if (seen.has(key) || used+length>budget) skipped.push(index);
        else { seen.add(key); selected.push(p); used += length; }
      }
    }
    return op === "verify_excerpts" ? {checks,all_valid: checks.length > 0 && checks.every(c => c.valid),count: checks.length}
      : {passages: selected,used_characters: used,remaining: budget-used,skipped_indices: skipped};
  }
  function chunkWindows(docs, window, overlap, limit) {
    requireValue(overlap < window, "Overlap must be smaller than the token window");
    const passages = [];
    let total = 0;
    for (const [id,text] of docs) {
      const tokens = lex(text), chars = [...text];
      for (let i = 0; i < tokens.length; i += window-overlap) {
        const j = Math.min(i+window,tokens.length);
        if (passages.length < limit) {
          const start = tokens[i].start, end = tokens[j-1].end;
          passages.push({id,start,end,quote:chars.slice(start,end).join("")});
        }
        total++;
        if (j === tokens.length) break;
      }
    }
    return {passages,total_windows:total};
  }
  function duplicateClusters(docs, threshold) {
    const keys = [...docs.keys()], shingles = [], graph = keys.map(() => []), links = [];
    for (const text of docs.values()) {
      const words = terms(text), width = Math.min(3,words.length), grams = new Set();
      if (width) for (let i=0; i<=words.length-width; i++) grams.add(JSON.stringify(words.slice(i,i+width)));
      shingles.push(grams);
    }
    for (let i = 0; i < keys.length; i++) {
      for (let j = i+1; j < keys.length; j++) {
        const a = shingles[i], b = shingles[j];
        let common = 0;
        for (const g of a) if (b.has(g)) common++;
        const similarity = common/(a.size+b.size-common);
        if (similarity >= threshold) {
          links.push({left:keys[i],right:keys[j],similarity:quantize(similarity)});
          graph[i].push(j); graph[j].push(i);
        }
      }
    }
    const groups = [], visited = new Set();
    for (let i = 0; i < keys.length; i++) {
      if (visited.has(i)) continue;
      const group = [], todo = [i];
      while (todo.length) {
        const j = todo.pop();
        if (visited.has(j)) continue;
        visited.add(j); group.push(keys[j]); todo.push(...graph[j]);
      }
      groups.push(group.sort(compare));
    }
    return {groups,links};
  }
  function metrics(ranking, judgments, k) {
    const grades = new Map(judgments.map(j => [j.id,j.grade]));
    const values = [...grades.values()].sort((a,b) => b-a);
    const cutoff = ranking.slice(0,k), hits = cutoff.map(id => grades.get(id)||0);
    const positive = values.filter(g=>g>0).length, found = hits.filter(g=>g>0).length;
    const first = hits.findIndex(g => g>0);
    const dcg = arr => arr.reduce((sum,g,i) => sum+(2**g-1)/Math.log2(i+2),0);
    const ideal = dcg(values.slice(0,k));
    return {precision_at_k:quantize(found/k),recall_at_k:positive?quantize(found/positive):null,
      reciprocal_rank_at_k:first>=0?quantize(1/(first+1)):0,ndcg_at_k:ideal?quantize(dcg(hits)/ideal):null,
      unjudged:cutoff.filter(id=>!grades.has(id))};
  }
  function vocabulary(op, docs, query, a) {
    const words = new Map([...docs].map(([id,text]) => [id,terms(text)]));
    const freq = new Map(), df = new Map();
    let tokens = 0;
    for (const list of words.values()) {
      tokens += list.length;
      for (const t of list) add(freq,t);
      for (const t of new Set(list)) add(df,t);
    }
    if (op === "term_statistics") return {documents:docs.size,total_tokens:tokens,
      terms:[...new Set(query)].map(term=>({term,occurrences:freq.get(term)||0,documents:df.get(term)||0}))};
    if (op === "feedback_terms") {
      const counts = new Map(), rows = [];
      for (const id of a.seeds) {
        requireValue(words.has(id),"Feedback references an unknown document");
        for (const t of words.get(id)) if (!query.includes(t)) add(counts,t);
      }
      for (const [term,count] of counts) if (df.get(term)<docs.size) {
        rows.push({term,score:quantize(count*Math.log((1+docs.size)/(1+df.get(term))))});
      }
      rows.sort((x,y)=>y.score-x.score||compare(x.term,y.term));
      return {suggestions:rows.slice(0,a.limit)};
    }
    const pairs = new Map(), left = new Map(), right = new Map();
    let total = 0;
    for (const list of words.values()) for (let i = 1; i < list.length; i++) {
      const x = list[i-1], y = list[i];
      add(pairs,JSON.stringify([x,y])); add(left,x); add(right,y); total++;
    }
    const rows = [];
    for (const [pair,count] of pairs) if (count >= a.minimum_count) {
      const [first,second] = JSON.parse(pair);
      rows.push({first,second,count,pmi_bits:quantize(Math.log2(count*total/(left.get(first)*right.get(second))))});
    }
    rows.sort((x,y)=>y.pmi_bits-x.pmi_bits||y.count-x.count||compare(x.first,y.first)||compare(x.second,y.second));
    return {pairs:rows.slice(0,a.limit),adjacencies:total};
  }
  return function compute(route, a) {
    requireValue(typeof route === "string" && route.startsWith("corpus."), "Unknown corpus operation");
    const op = route.slice(7);
    validate(op,a);
    const docs = new Map((a.documents||[]).map(d => [d.id,d.text]).sort(([x],[y]) => compare(x,y)));
    const query = a.query ? terms(a.query) : [];
    requireValue(!Object.hasOwn(a,"query") || (query.length>0 && query.length<=48), "Query needs 1 to 48 lexical terms");
    switch (op) {
      case "bm25": case "tfidf_cosine": return rankDocs(op,docs,query,a.limit);
      case "boolean_filter": {
        const [all,any,except] = [a.include_all,a.include_any,a.exclude].map(terms);
        requireValue(all.length || any.length || except.length, "Specify at least one filter term");
        const ranking = [];
        for (const [id,text] of docs) {
          const seen = new Set(terms(text));
          if (all.every(t=>seen.has(t)) && (!any.length||any.some(t=>seen.has(t))) &&
              !except.some(t=>seen.has(t))) ranking.push(id);
        }
        return {ranking};
      }
      case "phrase_concordance": return phraseHits(docs,query,a.radius,a.limit);
      case "minimum_cover": return shortestSpans(docs,query,a.limit);
      case "sentence_evidence": return sentenceEvidence(docs,query,a.ranking,a.limit);
      case "verify_excerpts": case "context_budget": return excerptResults(op,docs,a.passages,a.budget);
      case "token_windows": return chunkWindows(docs,a.window,a.overlap,a.limit);
      case "duplicate_clusters": return duplicateClusters(docs,a.threshold);
      case "rank_fusion": {
        const scores = new Map();
        for (const ranking of a.rankings) ranking.forEach((id,i) => add(scores,id,1/(a.k+i+1)));
        return scoreRows(scores,a.limit);
      }
      case "evaluate_ranking": return metrics(a.ranking,a.judgments,a.k);
      default: return vocabulary(op,docs,query,a);
    }
  };
})();
function pocketRetrievalCompute(route, args) {
  return pocketCorpus(route, args);
}

const H_CORPUS_ROUTES={"corpus.bm25":"Rank supplied documents using Okapi BM25 with length normalization and term saturation.","corpus.tfidf_cosine":"Rank supplied documents by cosine similarity of full TF-IDF vectors, including query length and corpus rarity.","corpus.boolean_filter":"Apply all, any and excluded term constraints to a supplied corpus.","corpus.phrase_concordance":"Find contiguous normalized phrase occurrences and return original source offsets and keyword-in-context windows.","corpus.minimum_cover":"Find the tightest source span containing every query term, including required repetitions.","corpus.sentence_evidence":"Extract source sentences with the most query term coverage, breaking ties by supplied document rank and position.","corpus.verify_excerpts":"Check exact excerpt text against document ID and half-open Unicode code point offsets.","corpus.context_budget":"Fit verified source excerpts to a character budget in priority order and report duplicate or over-budget omissions.","corpus.token_windows":"Split source documents into overlapping token windows with traceable source offsets and a total-window count.","corpus.duplicate_clusters":"Group connected near-duplicate documents by three-token shingle Jaccard similarity and retain the pairwise links.","corpus.rank_fusion":"Combine independent ranked ID lists with reciprocal rank fusion and deterministic tie breaking.","corpus.evaluate_ranking":"Score a ranked list against graded relevance judgments using precision, recall, reciprocal rank and nDCG at a cutoff.","corpus.collocations":"Rank adjacent token pairs by positional pointwise mutual information within the supplied documents.","corpus.feedback_terms":"Suggest corpus-specific expansion terms weighted by frequency in selected relevant documents and inverse document frequency.","corpus.term_statistics":"Count document frequencies and token occurrences for query terms, retaining zero-count terms."};
Object.assign(EXEC_ROUTE_DESCRIPTIONS,H_CORPUS_ROUTES);
export const toolNames=Object.freeze(Object.keys(H_CORPUS_ROUTES));
export function computeCorpus(route,args){
 if(!Object.hasOwn(H_CORPUS_ROUTES,route))throw new ExecRefused("Unknown corpus operation");
 return pocketRetrievalCompute(route,args);
}
