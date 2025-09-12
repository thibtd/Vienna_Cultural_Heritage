:param {
// Define the file path root and the individual file names required for loading.
// https://neo4j.com/docs/operations-manual/current/configuration/file-locations/
file_path_root: 'file:///',
file_0: 'Person_query.csv',
file_1: 'Building_query.csv',
file_2: 'Art_Query.csv',
};
// CONSTRAINT creation
// -------------------
//
// Create node uniqueness constraints, ensuring no duplicates for the given node label and ID property exist in the database. This also ensures no duplicates are introduced in future.
//
// NOTE: The following constraint creation syntax is valid for database version 4.4.0 and above.
CREATE CONSTRAINT `name_Person_uniq` IF NOT EXISTS
FOR (n: `Person`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Occupation_uniq` IF NOT EXISTS
FOR (n: `Occupation`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Institution_uniq` IF NOT EXISTS
FOR (n: `Institution`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Movement_uniq` IF NOT EXISTS
FOR (n: `Movement`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Group_uniq` IF NOT EXISTS
FOR (n: `Group`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Place_uniq` IF NOT EXISTS
FOR (n: `Place`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_uniq` IF NOT EXISTS
FOR (n: `ArtPiece`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_ArtType_uniq` IF NOT EXISTS
FOR (n: `ArtType`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_City_uniq` IF NOT EXISTS
FOR (n: `City`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Building_type_uniq` IF NOT EXISTS
FOR (n: `Building_type`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_district_uniq` IF NOT EXISTS
FOR (n: `District`)
REQUIRE (n.`name`) IS UNIQUE;
CREATE CONSTRAINT `name_Architectural_style_uniq` IF NOT EXISTS
FOR (n: `Architectural_style`)
REQUIRE (n.`name`) IS UNIQUE;

// ============================================================================
// File 1: Load all nodes from Person_query.csv
// All operations for a single row are done within one LOAD CSV command.
// ============================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_0) AS row
// --- Person ---
FOREACH (_ IN CASE WHEN row.personLabel IS NOT NULL AND row.personLabel <> '' THEN [1] ELSE [] END |
MERGE (p:Person {name: row.personLabel})
// Conditionally set dob only if a person was merged/found
FOREACH (__ IN CASE WHEN row.date_of_birthLabel IS NOT NULL AND row.date_of_birthLabel <> '' THEN [1] ELSE [] END |
SET p.dob = datetime(row.date_of_birthLabel)
)
)
// --- Institution ---
// FIX: Using anonymous node MERGE as the variable 'n' was not needed.
FOREACH (_ IN CASE WHEN row.institutionLabel IS NOT NULL AND row.institutionLabel <> '' THEN [1] ELSE [] END |
MERGE (:Institution {name: row.institutionLabel})
)
// --- Movement ---
FOREACH (_ IN CASE WHEN row.movementLabel IS NOT NULL AND row.movementLabel <> '' THEN [1] ELSE [] END |
MERGE (:Movement {name: row.movementLabel})
)
// --- Group ---
FOREACH (_ IN CASE WHEN row.groupLabel IS NOT NULL AND row.groupLabel <> '' THEN [1] ELSE [] END |
MERGE (:Group {name: row.groupLabel})
)
// --- City ---
FOREACH (_ IN CASE WHEN row.birth_placeLabel IS NOT NULL AND row.birth_placeLabel <> '' THEN [1] ELSE [] END |
MERGE (:City {name: row.birth_placeLabel})
);

// ============================================================================
// File 2: Load all nodes from Building_query.csv
// This is a NEW, separate query, indicated by the semicolon above.
// ============================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_1) AS row1
// --- Place ---
FOREACH (_ IN CASE WHEN row1.buildingLabel IS NOT NULL AND row1.buildingLabel <> '' THEN [1] ELSE [] END |
MERGE (:Place {name: row1.buildingLabel})
)
// --- Building Type ---
FOREACH (_ IN CASE WHEN row1.placeLabel IS NOT NULL AND row1.placeLabel <> '' THEN [1] ELSE [] END |
MERGE (:Building_type {name: row1.placeLabel})
)
// --- District ---
FOREACH (_ IN CASE WHEN row1.districtLabel IS NOT NULL AND row1.districtLabel <> '' THEN [1] ELSE [] END |
// FIX: Renamed to PascalCase for consistency
MERGE (:District {name: row1.districtLabel})
)
// --- Architectural Style ---
FOREACH (_ IN CASE WHEN row1.buildingStyleLabel IS NOT NULL AND row1.buildingStyleLabel <> '' THEN [1] ELSE [] END |
// FIX: Renamed to PascalCase for consistency
MERGE (:Architectural_style {name: row1.buildingStyleLabel})
);

// ============================================================================
// File 3: Load all nodes from Art_query.csv
// This is the third and final query.
// ============================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_2) AS row2
// --- Art Piece ---
FOREACH (_ IN CASE WHEN row2.artworkName IS NOT NULL AND row2.artworkName <> '' THEN [1] ELSE [] END |
MERGE (art:ArtPiece {name: row2.artworkName})
// Conditionally set genre
FOREACH (__ IN CASE WHEN row2.genreLabel IS NOT NULL AND row2.genreLabel <> '' THEN [1] ELSE [] END |
SET art.genre = row2.genreLabel
)
)
// --- Art Type ---
FOREACH (_ IN CASE WHEN row2.typeArtLabel IS NOT NULL AND row2.typeArtLabel <> '' THEN [1] ELSE [] END |
MERGE (:ArtType {name: row2.typeArtLabel})
);

// ====================================================================================
// File 1: Load all relationships from Person_query.csv
// This version separates the READ phase from the WRITE phase to be syntactically correct and robust.
// ====================================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_0) AS row
WITH row WHERE row.personLabel IS NOT NULL AND row.personLabel <> ''

// --- PHASE 1: READ all nodes for this row ---
// First, find the anchor/source node for this row.
MATCH (person:Person {name: row.personLabel})
// Next, find ALL potential target nodes. If they don't exist, they will be null.
OPTIONAL MATCH (student:Person {name: row.studentsLabel})
OPTIONAL MATCH (mentor:Person {name: row.mentorsLabel})
OPTIONAL MATCH (occupation:Occupation {name: row.occupationLabel})
OPTIONAL MATCH (institution:Institution {name: row.institutionLabel})
OPTIONAL MATCH (movement:Movement {name: row.movementLabel})
OPTIONAL MATCH (group:Group {name: row.groupLabel})
OPTIONAL MATCH (museum:Place {name: row.museumsLabel})
OPTIONAL MATCH (work:ArtPiece {name: row.notable_workLabel})
OPTIONAL MATCH (city:City {name: row.birth_placeLabel})

// --- PHASE 2: WRITE all relationships for this row ---
// Now that all reading is done, we can safely write the relationships conditionally.
FOREACH (_ IN CASE WHEN student IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:HAS_STUDENT]->(student))
FOREACH (_ IN CASE WHEN mentor IS NOT NULL THEN [1] ELSE [] END | MERGE (mentor)-[:STUDENT_OF]->(person))
FOREACH (_ IN CASE WHEN occupation IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:OCCUPATION]->(occupation))
FOREACH (_ IN CASE WHEN institution IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:EDUCATED_IN]->(institution))
FOREACH (_ IN CASE WHEN movement IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:BELONGS_TO]->(movement))
FOREACH (_ IN CASE WHEN group IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:PART_OF]->(group))
FOREACH (_ IN CASE WHEN museum IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:HAS_WORKS_IN]->(museum))
FOREACH (_ IN CASE WHEN work IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:NOTABLE_WORK]->(work))
FOREACH (_ IN CASE WHEN city IS NOT NULL THEN [1] ELSE [] END | MERGE (person)-[:BORN_IN]->(city));


// ====================================================================================
// File 2: Load all relationships from Building_query.csv
// ====================================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_1) AS row
WITH row WHERE row.buildingLabel IS NOT NULL AND row.buildingLabel <> ''

// --- PHASE 1: READ ---
MATCH (building:Place {name: row.buildingLabel})
OPTIONAL MATCH (btype:Building_type {name: row.placeLabel})
OPTIONAL MATCH (District:District {name: row.districtLabel})
OPTIONAL MATCH (architect:Person {name: row.architectLabel})
OPTIONAL MATCH (style:Architectural_style {name: row.buildingStyleLabel})
OPTIONAL MATCH (part_of:Place {name: row.part_ofLabel})
OPTIONAL MATCH (has_part:Place {name: row.has_partLabel})

// --- PHASE 2: WRITE ---
FOREACH (_ IN CASE WHEN btype IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:BUILDING_TYPE]->(btype))
FOREACH (_ IN CASE WHEN District IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:LOCATED_IN]->(District))
FOREACH (_ IN CASE WHEN architect IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:BUILT_BY]->(architect))
FOREACH (_ IN CASE WHEN style IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:HAS_STYLE]->(style))
FOREACH (_ IN CASE WHEN part_of IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:IS_PART_OF]->(part_of))
FOREACH (_ IN CASE WHEN has_part IS NOT NULL THEN [1] ELSE [] END | MERGE (building)-[:HAS_PART]->(has_part));


// ====================================================================================
// File 3: Load all relationships from Art_Query.csv
// ====================================================================================
LOAD CSV WITH HEADERS FROM ($file_path_root + $file_2) AS row
// BUG FIX: Match ArtPiece using 'artworkName'
WITH row WHERE row.artworkName IS NOT NULL AND row.artworkName <> ''

// --- PHASE 1: READ ---
MATCH (artwork:ArtPiece {name: row.artworkName})
OPTIONAL MATCH (artType:ArtType {name: row.typeArtLabel})
OPTIONAL MATCH (creator:Person {name: row.creatorLabel})
OPTIONAL MATCH (movement:Movement {name: row.movementLabel})
OPTIONAL MATCH (location:Place {name: row.locationLabel})

// --- PHASE 2: WRITE ---
FOREACH (_ IN CASE WHEN artType IS NOT NULL THEN [1] ELSE [] END | MERGE (artwork)-[:ART_TYPE]->(artType))
FOREACH (_ IN CASE WHEN creator IS NOT NULL THEN [1] ELSE [] END | MERGE (artwork)-[:CREATED_BY]->(creator))
FOREACH (_ IN CASE WHEN movement IS NOT NULL THEN [1] ELSE [] END | MERGE (artwork)-[:BELONGS_TO]->(movement))
FOREACH (_ IN CASE WHEN location IS NOT NULL THEN [1] ELSE [] END | MERGE (artwork)-[:STORED_IN]->(location));