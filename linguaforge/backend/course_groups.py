"""Group book lessons without discarding file-level provenance."""
def source_condition(source,alias='s'):
    if source in ('minna-n5','local-minna'):
        course='minna-1' if source=='minna-n5' else 'minna-2'
        return f"({alias}.source_id=? OR json_extract({alias}.metadata,'$.course')=?)",[source,course]
    return f'{alias}.source_id=?',[source]

def course_for(level,lessons,source,explicit=None):
    if explicit:return explicit
    if 'minna' in source.lower():
        if level=='N5' and all(1<=n<=25 for n in lessons):return 'minna-1'
        if level=='N4' and all(26<=n<=50 for n in lessons):return 'minna-2'
    return None

def title_for_source(row):
    import json
    course=json.loads(row['metadata']).get('course')
    if row['source_id']=='minna-n5' or course=='minna-1':return 'Minna 1'
    if row['source_id']=='local-minna' or course=='minna-2':return 'Minna 2'
    return row['title']
