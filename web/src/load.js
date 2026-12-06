// Replay web/public/graph.json (written by `python -m playable.export`) into an in-memory Relate database.
// Works in the browser (a Web Worker) and in Node. `db` is a RelateDb from @relate/relate-wasm.
const BATCH = 2000;

function run(db, query, rows) {
  for (let i = 0; i < rows.length; i += BATCH) {
    const env = JSON.parse(db.execute(query, JSON.stringify({ rows: rows.slice(i, i + BATCH) })));
    if (env.error) throw new Error(`${env.error.message || JSON.stringify(env.error)}\n${query}`);
  }
}

const D = (f) => `CASE WHEN r.${f} IS NULL THEN null ELSE date(r.${f}) END`;

export function loadGraph(db, g, onProgress = () => {}) {
  const steps = [
    ['indexes', () => {
      for (const s of [
        'CREATE INDEX work_key IF NOT EXISTS FOR (n:Work) ON (n.key)',
        'CREATE INDEX release_key IF NOT EXISTS FOR (n:Release) ON (n.key)',
        'CREATE INDEX platform_id IF NOT EXISTS FOR (n:Platform) ON (n.id)',
        'CREATE INDEX service_id IF NOT EXISTS FOR (n:Service) ON (n.id)',
        'CREATE INDEX store_id IF NOT EXISTS FOR (n:Store) ON (n.id)',
      ]) db.execute(s);
    }],
    ['platforms', () => run(db, `UNWIND $rows AS r CREATE (:Platform {id: r.id, name: r.name, current: r.current, released: ${D('released')}})`, g.platforms)],
    ['services', () => run(db, 'UNWIND $rows AS r CREATE (:Service {id: r.id, name: r.name, source: r.source})', g.services)],
    ['stores', () => run(db, 'UNWIND $rows AS r CREATE (:Store {id: r.id, name: r.name})', g.stores)],
    ['works', () => run(db, 'UNWIND $rows AS r CREATE (:Work {key: r.key, title: r.title, year: r.year})', g.works)],
    ['releases', () => run(db, 'UNWIND $rows AS r CREATE (:Release {key: r.key, title: r.title, kind: r.kind, year: r.year})', g.releases)],
    ['links', () => {
      const R = g.rels;
      run(db, 'UNWIND $rows AS r MATCH (a:Platform {id: r.a}), (b:Platform {id: r.b}) CREATE (a)-[:PLAYS {source: r.source}]->(b)', R.PLAYS);
      run(db, 'UNWIND $rows AS r MATCH (a:Service {id: r.a}), (b:Platform {id: r.b}) CREATE (a)-[:ON]->(b)', R.SERVICE_ON);
      run(db, 'UNWIND $rows AS r MATCH (a:Store {id: r.a}), (b:Platform {id: r.b}) CREATE (a)-[:ON]->(b)', R.STORE_ON);
      run(db, 'UNWIND $rows AS r MATCH (a:Service {id: r.a}), (b:Service {id: r.b}) CREATE (a)-[:INCLUDES_TIER]->(b)', R.INCLUDES_TIER);
      run(db, 'UNWIND $rows AS r MATCH (a:Store {id: r.a}), (b:Platform {id: r.b}) CREATE (a)-[:SHOP_FOR]->(b)', R.SHOP_FOR || []);
    }],
    ['release_of', () => run(db, 'UNWIND $rows AS r MATCH (a:Release {key: r.a}), (b:Work {key: r.b}) CREATE (a)-[:RELEASE_OF {via: r.via, source: r.source}]->(b)', g.rels.RELEASE_OF)],
    ['derived_from', () => run(db, 'UNWIND $rows AS r MATCH (a:Work {key: r.a}), (b:Work {key: r.b}) CREATE (a)-[:DERIVED_FROM {kind: r.kind, source: r.source}]->(b)', g.rels.DERIVED_FROM)],
    ['runs_on', () => run(db, `UNWIND $rows AS r MATCH (a:Release {key: r.a}), (b:Platform {id: r.b}) CREATE (a)-[:RUNS_ON {mode: r.mode, from: ${D('from')}, until: ${D('until')}, source: r.source}]->(b)`, g.rels.RUNS_ON)],
    ['offers', () => run(db, `UNWIND $rows AS r MATCH (a:Service {id: r.a}), (b:Release {key: r.b}) CREATE (a)-[:OFFERS {from: ${D('from')}, until: ${D('until')}, source: r.source}]->(b)`, g.rels.OFFERS)],
    ['sells', () => run(db, `UNWIND $rows AS r MATCH (a:Store {id: r.a}), (b:Release {key: r.b}) CREATE (a)-[:SELLS {from: ${D('from')}, until: ${D('until')}, source: r.source}]->(b)`, g.rels.SELLS)],
    ['not_listed', () => run(db, `UNWIND $rows AS r MATCH (a:Store {id: r.a}), (b:Release {key: r.b}) CREATE (a)-[:NOT_LISTED {checked: ${D('checked')}}]->(b)`, g.rels.NOT_LISTED || [])],
    ['fulltext', () => db.execute('CREATE FULLTEXT INDEX work_title IF NOT EXISTS FOR (n:Work) ON EACH [n.title]')],
  ];
  steps.forEach(([name, fn], i) => { fn(); onProgress(name, (i + 1) / steps.length); });
}
