# Diccionario de datos interactivo

Abre `diccionario.html` en un navegador moderno. No requiere servidor ni dependencias externas.

## Archivos

- `diccionario.html`: interfaz adaptable a móvil, búsqueda instantánea y tablas desplegables.
- `dictionary-data.js`: tablas, campos, relaciones, conteos y objetos programables leídos del respaldo SQL.
- `../modelo-relacional/eer-data.json` y `eer-data.js`: metadatos que alimentan el modelo relacional.
- `../build_codex_data.py`: reconstruye ambos artefactos desde `../../backups/db_test_7b_12-11-26.sql`.
- `build_dictionary.py`: punto de entrada compatible para ejecutar el generador compartido.

Para regenerar los datos después de cambiar el respaldo, ejecuta desde la carpeta del proyecto:

```powershell
python .\Practica03\codex\build_codex_data.py
```

Las descripciones son inferencias basadas en los nombres del esquema. Las filas se cuentan a partir de las sentencias `INSERT INTO` del respaldo; las tablas sin `INSERT` se muestran con cero registros incluidos en ese archivo.
