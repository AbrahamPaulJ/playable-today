// The graph type: the schema of the store, enforced by Relate itself. The build (src/playable/build.py) runs this
// statement on the empty store before loading anything, so every write after it, the build's, the nightly live
// update's or anyone's, is checked by the engine: a node without its key, a property of the wrong type, or a
// relationship between the wrong labels is refused (ConstraintValidationFailed) and the transaction does not commit.
// Labels and relationship types not declared here stay allowed (a graph type is open). `IS KEY` = present and unique.
// Show it on the store: SHOW CURRENT GRAPH TYPE (queries/saved/graph-type.cypher).
ALTER CURRENT GRAPH TYPE SET {
  (w:Work => {key :: STRING IS KEY, title :: STRING NOT NULL, year :: INTEGER, mobygames :: STRING,
              source :: STRING NOT NULL}),
  (r:Release => {key :: STRING IS KEY, title :: STRING NOT NULL, kind :: STRING NOT NULL, year :: INTEGER,
                 source :: STRING NOT NULL}),
  (p:Platform => {id :: STRING IS KEY, name :: STRING NOT NULL, current :: BOOLEAN NOT NULL, qid :: STRING,
                  released :: DATE}),
  (s:Service => {id :: STRING IS KEY, name :: STRING NOT NULL, source :: STRING}),
  (t:Store => {id :: STRING IS KEY, name :: STRING NOT NULL}),
  (f:FeedRun => {feed :: STRING NOT NULL, at :: DATE NOT NULL, joined :: INTEGER NOT NULL, left :: INTEGER NOT NULL,
                 source :: STRING NOT NULL}),
  // A game and what it lives on in: remaster, port, compilation, edition (same: true) or remake/based on (same: false).
  (w)-[:DERIVED_FROM => {kind :: STRING NOT NULL, same :: BOOLEAN NOT NULL, source :: STRING NOT NULL}]->(w),
  (r)-[:RELEASE_OF => {via :: STRING NOT NULL, source :: STRING NOT NULL}]->(w),
  (r)-[:RUNS_ON => {mode :: STRING NOT NULL, from :: DATE, until :: DATE, source :: STRING NOT NULL}]->(p),
  (t)-[:SELLS => {from :: DATE, until :: DATE, source :: STRING NOT NULL, from_is_harvest_day :: BOOLEAN,
                  until_is_harvest_day :: BOOLEAN}]->(r),
  (s)-[:OFFERS => {from :: DATE, until :: DATE, source :: STRING NOT NULL, from_is_harvest_day :: BOOLEAN,
                   until_is_harvest_day :: BOOLEAN}]->(r),
  (t)-[:NOT_LISTED => {checked :: DATE, query :: STRING, source :: STRING NOT NULL}]->(r),
  (s)-[:INCLUDES_TIER =>]->(s),
  (p)-[:PLAYS => {source :: STRING NOT NULL, note :: STRING}]->(p),
  (t)-[:SHOP_FOR =>]->(p),
  // ON is both Service -> Platform and Store -> Platform; a relationship type is declared once, so only its end is fixed.
  ()-[:ON =>]->(p)
}
