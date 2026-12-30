from .course_groups import source_condition

def item_filter(search='', item_type='', level='', source='', tag='', lesson=''):
    clauses, args = ['1=1'], []
    if search:
        clauses.append("(i.japanese LIKE ? OR i.reading LIKE ? OR i.english LIKE ? OR EXISTS(SELECT 1 FROM item_sources t WHERE t.item_id=i.id AND json_extract(t.metadata,'$.display_title') LIKE ?))")
        args.extend([f'%{search}%']*4)
    if item_type:
        clauses.append('i.type=?');args.append(item_type)
    if level:
        clauses.append('(i.level=? OR EXISTS(SELECT 1 FROM item_sources s WHERE s.item_id=i.id AND s.level=?))')
        args.extend([level,level])
    if source:
        if source=='starter':
            clauses.append('NOT EXISTS(SELECT 1 FROM item_sources s WHERE s.item_id=i.id)')
        else:
            condition,values=source_condition(source)
            clauses.append(f'EXISTS(SELECT 1 FROM item_sources s WHERE s.item_id=i.id AND {condition})');args.extend(values)
    if tag:
        clauses.append('i.tags LIKE ?');args.append(f'%{tag}%')
    if lesson:
        condition,values=source_condition(source) if source and source!='starter' else ('1=1',[])
        clauses.append(f'EXISTS(SELECT 1 FROM item_sources s WHERE s.item_id=i.id AND s.lesson=? AND {condition})')
        args.extend([lesson,*values])
    return ' AND '.join(clauses),args


def find_items(conn,search='',item_type='',level='',source='',tag='',limit=10000,offset=0,lesson=''):
    where,args=item_filter(search,item_type,level,source,tag,lesson)
    total=conn.execute(f'SELECT count(*) FROM items i WHERE {where}',args).fetchone()[0]
    rows=conn.execute(f'''SELECT i.*,coalesce((SELECT json_extract(x.metadata,'$.display_title') FROM item_sources x
        WHERE x.item_id=i.id AND json_extract(x.metadata,'$.display_title') IS NOT NULL ORDER BY x.rowid DESC LIMIT 1),
        CASE WHEN i.type='grammar' THEN i.english ELSE '' END) display_title,
        (SELECT count(*) FROM review_states r WHERE r.item_id=i.id) studied
        FROM items i WHERE {where} ORDER BY i.id LIMIT ? OFFSET ?''',[*args,limit,offset]).fetchall()
    return {'items':[dict(r) for r in rows],'total':total,'limit':limit,'offset':offset}
