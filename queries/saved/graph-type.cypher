// title: The schema the engine enforces (graph type)
// The store's graph type, as Relate reports it: every label with its typed properties (IS KEY = present and unique)
// and every relationship type with the labels at its ends. The build sets it before loading anything
// (queries/schema.cypher), so a write that breaks it is refused by the engine, not by our code.
// params: {}
SHOW CURRENT GRAPH TYPE YIELD specification
RETURN specification
