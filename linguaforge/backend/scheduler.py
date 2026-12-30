import json
from datetime import datetime, timezone
from fsrs import Scheduler, Card, Rating

scheduler = Scheduler(desired_retention=0.9, enable_fuzzing=False)


def utcnow():
    return datetime.now(timezone.utc)


def review(conn, item_id, direction, rating, log_id=None):
    existing = conn.execute('SELECT card_json FROM review_states WHERE item_id=? AND direction=?',
                            (item_id, direction)).fetchone()
    card = Card.from_dict(json.loads(existing['card_json'])) if existing else Card()
    now = utcnow()
    card, _ = scheduler.review_card(card, Rating(rating), review_datetime=now)
    conn.execute('''INSERT INTO review_states(item_id,direction,card_json,due) VALUES(?,?,?,?)
                    ON CONFLICT(item_id,direction) DO UPDATE SET card_json=excluded.card_json,due=excluded.due''',
                 (item_id, direction, json.dumps(card.to_dict()), card.due.isoformat()))
    if log_id:
        conn.execute('UPDATE review_logs SET rating=?,reviewed_at=? WHERE id=?', (rating, now.isoformat(), log_id))
    else:
        conn.execute('INSERT INTO review_logs(item_id,direction,rating,correct,answered_at,reviewed_at) VALUES(?,?,?,?,?,?)',
                     (item_id, direction, rating, int(rating > 1), now.isoformat(), now.isoformat()))
    return {'due': card.due.isoformat(), 'item_id': item_id, 'direction': direction}
