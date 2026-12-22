"""Shared domain policy; intentionally independent of backend."""
def decide(view, field):
    values = {row['details'][field] for row in view if field in row['details']}
    if field == 'direction':
        return 'wait' if not values else 'investigate' if len(values)>1 else 'search_'+next(iter(values))
    if field == 'coat':
        return 'verify_identity' if len(values)!=1 else 'identify_'+next(iter(values))
    if field == 'access':
        return 'enter' if values=={'open'} else 'hold'
    if field == 'quantity':
        return 'allocate_'+next(iter(values)) if len(values)==1 else 'check_stock'
    raise ValueError('unknown host policy')
