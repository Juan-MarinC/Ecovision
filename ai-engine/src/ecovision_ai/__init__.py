"""Motor de IA de EcoVision (ADR-0003): servicio interno, sin estado y sin base de datos.

Hoy mide la calidad de la foto. El detector de residuos (ADR-0007) se conecta en el paso 2 de F5a;
el contrato con el backend (API_DESIGN §4) ya trae `detections` y `summary`.
"""
