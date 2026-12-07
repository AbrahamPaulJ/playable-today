// title: Nightly live updates written to the store
// The nightly live updates written into this store: one (:FeedRun) node per run that changed something.
// params: {}
MATCH (f:FeedRun)
RETURN f.at AS date, f.feed AS feed, f.joined AS joined, f.left AS left, f.source AS source
ORDER BY date DESC
LIMIT 30
