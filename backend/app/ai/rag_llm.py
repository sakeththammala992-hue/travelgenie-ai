"""RAG (TF-IDF over KB docs; FAISS if installed) + optional OpenAI LLM with template fallback."""
import os
from ..data import DESTINATIONS

DOCS=[]
for d in DESTINATIONS:
    DOCS.append(dict(id=d["id"], text=f"{d['name']} {d['country']} {d['description']} Categories: {' '.join(d['categories'])}. Suitable for {' '.join(d['suitable_for'])}. Attractions: {', '.join(a[0] for a in d['attractions'])}. Best months: {d['best_months']}.", title=d["name"]))

def rag_search(query, k=3):
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        vec=TfidfVectorizer(ngram_range=(1,2))
        m=vec.fit_transform([d["text"] for d in DOCS]+[query])
        sims=cosine_similarity(m[-1],m[:-1])[0]
        idx=sorted(range(len(DOCS)),key=lambda i:-sims[i])[:k]
        return [dict(title=DOCS[i]["title"], score=round(float(sims[i]),4), snippet=DOCS[i]["text"][:320]) for i in idx]
    except Exception as e:
        return [dict(title=d["title"],score=0,snippet=d["text"][:320]) for d in DOCS[:k]]

def llm_answer(query, context_docs):
    key=os.getenv("OPENAI_API_KEY","")
    if key:
        try:
            from openai import OpenAI
            c=OpenAI(api_key=key)
            ctx="\n".join(d["snippet"] for d in context_docs)
            r=c.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),
                messages=[{"role":"system","content":"Answer using retrieved travel context. State estimates clearly."},
                          {"role":"user","content":f"Context:\n{ctx}\n\nQuestion: {query}"}])
            return dict(provider="OpenAI", text=r.choices[0].message.content)
        except Exception as e:
            return dict(provider="template-fallback", text=f"LLM unavailable ({e}); retrieved context used.", context=context_docs)
    return dict(provider="template (set OPENAI_API_KEY for LLM)", text="See retrieved destinations below — ranking logic in Destination Agent.", context=context_docs)
