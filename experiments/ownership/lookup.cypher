MATCH (r:Ownership)-[:FOR_TEAM]->(t:Team {id: $team})
WHERE r.effective <= $day AND r.recorded <= $cutoff
RETURN r.owner AS owner, r.effective AS start_day, r.recorded AS seen_day
ORDER BY start_day DESC, seen_day DESC, r.id DESC LIMIT 1
