CREATE VECTOR INDEX personIndex IF NOT EXISTS
FOR (person:Person)
ON person.embedding
OPTIONS { indexConfig: {
 `vector.dimensions`: 1024,
 `vector.similarity_function`: 'cosine'
}};

CREATE VECTOR INDEX artPieceIndex IF NOT EXISTS
FOR (art:ArtPiece)
ON art.embedding
OPTIONS { indexConfig: {
 `vector.dimensions`: 1024,
 `vector.similarity_function`: 'cosine'
}};

CREATE VECTOR INDEX PlaceIndex IF NOT EXISTS
FOR (place:Place)
ON place.embedding
OPTIONS { indexConfig: {
 `vector.dimensions`: 1024,
 `vector.similarity_function`: 'cosine'
}};
SHOW INDEXES;