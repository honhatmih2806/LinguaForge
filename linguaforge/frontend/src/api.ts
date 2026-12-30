export type Item = { id: number; display_title?:string; type: string; japanese: string; reading: string; english: string; level: string; tags: string; studied: number }
export type ItemDetail = Item & { sentences: { ja: string; en: string; vi?:string; source: string }[]; kanji: { onyomi: string; kunyomi: string; han_viet: string; strokes: number; radical: string } | null; grammar?:{formation:string;notes:string}|null; sources?:{title:string;url:string;license:string;level:string;lesson:string;details?:{vietnamese?:string;notes?:string;page?:string}|null}[]; reviews: {direction: string; due: string}[] }
export type Question = { id: number; item_id: number; japanese?: string; kind: string; direction: string; prompt: string; answers?: string[]; choices: string[]; explanation?: string; status: string; metadata: {hint?: string; reading?: string; audio_text?: string; left?: {id: string; text: string}[]; right?: string[]} }
export type Answer = string | Record<string, string>
export type Feedback = { correct: boolean | null; answers: string[]; explanation: string; log_id: number }
export type Session = { questions: Question[]; due_count: number; new_count: number; backlog: boolean; daily_new_studied: number }
export type Stats = { total: number; by_type: Record<string, number>; studied: number; due: number; drafts: number; reviews: number; accuracy: number | null; minutes: number; streak: number; activity: {date: string; count: number; correct: number}[]; weak_items: (Item & {attempts: number; accuracy: number})[]; topics: {topic: string; attempts: number; accuracy: number}[]; exams: {id: number; mode: string; score: number; total: number; created_at: string}[] }
export type ExamResult = {score: number; total: number; recommendation: string; results: {question_id: number; correct: boolean; answers: string[]; explanation: string}[]}
export type Catalog={levels:{level:string;items:Record<string,number>;documents:number;audio:number;exams:number}[];sources:{id:string;title:string;url:string;license:string;description:string;attribution:string;revision:string}[];dictionary_entries:number;jobs:{name:string;status:string;message:string;updated_at:string}[];book_pages:number;ocr_pages:number;image_pages_pending:number}
export type Document={id:number;title:string;filename:string;format:string;level:string;series:string;lesson:string;category:string;page_count:number;status:string;text_pages:number;ocr_pages:number;answered_pages:number}
export type BookPage={page_number:number;origin:string;confidence:number|null;lesson:string;section:string;reviewed:number;preview?:string;text:string;saved:{answer:string;rating:number|null;updated_at:string}|null}
export type BookDetail=Document&{pages:BookPage[]}
export type AudioTrack={id:number;title:string;filename:string;level:string;lesson:string;book_id:number|null;source_url:string;has_transcript:boolean}
export type ExamSet={id:number;title:string;level:string;description:string;minutes:number;source:string;question_count:number}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(path, { method, headers: body instanceof FormData ? undefined : {'Content-Type': 'application/json'}, body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body) })
  if (!response.ok) {
    let detail: unknown = response.statusText
    try { detail = (await response.json()).detail } catch { /* response may be non-JSON */ }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  return response.json() as Promise<T>
}

export const kindNames: Record<string,string> = {flashcard:'Flashcards', mcq:'Multiple choice', typing:'Type the answer', cloze:'Fill in the blank', matching:'Match the pairs', ordering:'Build a sentence', dictation:'Listen & write'}
export const directions: Record<string,string> = {ja_en:'Japanese → English', en_ja:'English → Japanese', reading:'Kanji → Reading'}
export const JLPT_LEVELS=['N5','N4','N3','N2','N1']
export const levelNames:Record<string,string>={N5:"Foundations",N4:"Upper beginner",N3:"Intermediate",N2:"Upper intermediate",N1:"Advanced"}
export type WebResource={id:number;url:string;title:string;category:string;level:string;series:string;unit:string;lesson:string;year:number|null;month:number|null;checked_at:string;availability:string;note:string;bookmarked:number;status:string;notes:string;asset_count?:number;assets?:{id:number;title:string;level:string;kind:'document'|'audio'}[]}
