# EcoVision Medellín

## Documento maestro del proyecto

**Versión:** 1.0\
**Tipo de proyecto:** Plataforma web de inteligencia ambiental urbana y
participación ciudadana.\
**Territorio objetivo:** Medellín, Antioquia, Colombia.\
**Primer territorio piloto:** Barrio Tejelo, comuna 5 (Castilla).\
**Enfoque:** Tecnología, inteligencia artificial, geolocalización y
participación comunitaria.

------------------------------------------------------------------------

## 1. Visión del proyecto

EcoVision Medellín es una plataforma tecnológica que busca contribuir a
la identificación, seguimiento y recuperación de espacios afectados por
la acumulación inadecuada de residuos en Medellín.

La solución integrará información geográfica, fotografías, inteligencia
artificial y participación ciudadana para identificar puntos críticos de
residuos, conocer su ubicación, verificar su estado y facilitar el
seguimiento de las acciones de limpieza.

La plataforma pretende convertir información dispersa en conocimiento
útil para las comunidades y, potencialmente, para las entidades
responsables de la gestión ambiental.

Su propósito no es únicamente mostrar dónde hay basura, sino ayudar a
comprender dónde se presentan los problemas, cómo evolucionan, cuáles se
repiten y qué lugares han sido recuperados.

### Principio fundamental

**La tecnología debe ser compleja por dentro y sencilla por fuera.**

Cualquier ciudadano, independientemente de su edad o experiencia
tecnológica, debería poder reportar un problema ambiental en menos de un
minuto.

## 2. Problema que busca resolver

En diferentes sectores de Medellín se presentan acumulaciones de
residuos, escombros, muebles abandonados y otros elementos que afectan
el espacio público.

Entre las dificultades que se busca abordar están:

-   Falta de información centralizada sobre los puntos críticos.
-   Dificultad para conocer si un lugar continúa afectado o ya fue
    intervenido.
-   Ausencia de seguimiento histórico y evidencia de recuperación.
-   Poca participación ciudadana en la identificación y verificación de
    estos problemas.
-   Dificultad para reconocer sectores donde la acumulación de residuos
    se repite.
-   Información geográfica y ambiental que puede encontrarse dispersa en
    diferentes fuentes.

EcoVision busca ofrecer una herramienta que conecte estos elementos.

## 3. Objetivos

### Objetivo general

Desarrollar una plataforma web que permita identificar, geolocalizar,
verificar y monitorear puntos críticos de acumulación de residuos en
Medellín mediante herramientas de inteligencia artificial, información
geográfica y participación ciudadana.

### Objetivos específicos

1.  Crear un sistema de reportes ciudadanos mediante fotografías y
    ubicación geográfica.
2.  Implementar un mapa interactivo que permita consultar la situación
    ambiental de diferentes sectores.
3.  Incorporar mecanismos de validación comunitaria para verificar los
    reportes.
4.  Desarrollar un componente de visión artificial para analizar
    fotografías e identificar posibles acumulaciones de residuos.
5.  Integrar fuentes de información geográfica y satelital cuando sean
    técnicamente útiles y estén disponibles bajo condiciones de uso
    compatibles.
6.  Registrar intervenciones y documentar la recuperación de espacios
    afectados.
7.  Generar indicadores que permitan analizar la evolución de los
    problemas ambientales por comuna y barrio.

## 4. Usuarios de la plataforma

### 4.1 Ciudadanos

Personas que encuentran acumulaciones de residuos y desean reportarlas,
consultar problemas cercanos o colaborar con su comunidad.

No deberán necesitar conocimientos técnicos ni crear una cuenta
obligatoriamente para realizar un reporte básico.

### 4.2 Colaboradores comunitarios

Ciudadanos que desean participar activamente confirmando reportes,
aportando fotografías recientes y haciendo seguimiento a los problemas
de su sector.

### 4.3 Administradores y moderadores

Usuarios encargados de verificar reportes, gestionar información,
revisar posibles duplicados y mantener la calidad de los datos.

### 4.4 Entidades y organizaciones ambientales

Posibles usuarios institucionales que, mediante acuerdos de
colaboración, podrán consultar información, registrar intervenciones y
utilizar los indicadores de la plataforma.

## 5. Funcionalidades principales

### Módulo 1. Reportes ciudadanos

Permitirá registrar una situación ambiental mediante un proceso
sencillo.

Información del reporte:

-   Fotografía del lugar.
-   Ubicación geográfica.
-   Tipo de residuo.
-   Fecha y hora.
-   Descripción opcional.
-   Identificador único del reporte.

Categorías iniciales:

-   Basura acumulada.
-   Escombros.
-   Muebles y objetos abandonados.
-   Residuos voluminosos.
-   Otros residuos.

El sistema deberá permitir tomar una fotografía directamente desde el
celular o cargar una imagen existente.

La ubicación podrá obtenerse mediante GPS, siempre con autorización del
usuario, o seleccionarse manualmente.

### Módulo 2. Mapa de actividad ambiental

Será una de las funcionalidades protagonistas de EcoVision.

Permitirá visualizar los problemas ambientales registrados y conocer su
evolución geográfica.

Capas principales:

-   Reportes nuevos.
-   Puntos críticos confirmados.
-   Lugares en intervención.
-   Lugares solucionados.
-   Puntos con reincidencia.
-   Concentración geográfica de reportes.

Estados visuales:

-   Amarillo: pendiente de verificación.
-   Rojo: problema confirmado.
-   Azul: en intervención.
-   Verde: limpieza verificada.

Cada punto tendrá una ficha con fotografías, ubicación, fecha, estado e
historial.

También existirá una alternativa de visualización mediante lista para
las personas que no estén familiarizadas con los mapas.

### Módulo 3. Participación ciudadana

Los ciudadanos podrán ayudar a verificar los reportes de otras personas.

Acciones disponibles:

-   Confirmar que el problema continúa.
-   Informar que el lugar aparentemente fue limpiado.
-   Adjuntar una fotografía reciente.
-   Consultar el estado del reporte.

Las confirmaciones deberán conservarse como registros individuales con
su fecha y evidencia correspondiente.

Una votación no podrá cerrar automáticamente un reporte. Las limpiezas
deberán pasar por un proceso de verificación.

### Módulo 4. Inteligencia artificial

Este módulo analizará las fotografías recibidas para identificar
posibles residuos y acumulaciones.

Tecnologías candidatas:

-   Python.
-   PyTorch.
-   YOLO.
-   OpenCV.

Responsabilidades:

-   Identificar objetos y residuos.
-   Clasificar posibles tipos de acumulación.
-   Estimar el nivel de confianza de las detecciones.
-   Ayudar a priorizar reportes.
-   Comparar fotografías de un mismo lugar cuando existan condiciones
    adecuadas.

La inteligencia artificial funcionará como herramienta de asistencia. No
deberá confirmar automáticamente que existe un punto crítico ni declarar
una intervención exitosa sin validación correspondiente.

### Módulo 5. Intervenciones y recuperación

Permitirá documentar las acciones realizadas sobre los puntos críticos.

Información:

-   Reporte asociado.
-   Fecha de intervención.
-   Responsable u organización.
-   Evidencia fotográfica anterior.
-   Evidencia fotográfica posterior.
-   Estado de la intervención.
-   Observaciones.

Se conservará el historial para identificar lugares donde el problema
reaparece.

### Módulo 6. Analítica ambiental

Permitirá consultar información agregada sobre la situación ambiental de
la ciudad.

Indicadores iniciales:

-   Reportes recibidos.
-   Reportes confirmados.
-   Puntos críticos activos.
-   Lugares recuperados.
-   Intervenciones registradas.
-   Tiempo promedio de resolución.
-   Sectores con reincidencia.
-   Distribución por tipo de residuo.
-   Participación ciudadana.

Los indicadores deberán interpretarse teniendo en cuenta factores como
población, extensión territorial y participación ciudadana. Una mayor
cantidad de reportes no significa necesariamente que un sector esté más
contaminado.

### Módulo 7. Fuentes geográficas y satelitales

Se investigarán e integrarán progresivamente fuentes como:

-   GeoMedellín.
-   MEData.
-   Copernicus Sentinel-2.
-   Landsat.
-   Google Earth Engine, sujeto a sus condiciones de acceso y uso.
-   Otras fuentes públicas de información ambiental y territorial.

Estas fuentes se utilizarán para complementar el análisis territorial,
identificar cambios y estudiar patrones ambientales.

No se asumirá que las imágenes satelitales permiten identificar bolsas
de basura o residuos pequeños en las calles. Para esas tareas serán
necesarias fotografías de mayor resolución.

## 6. Experiencia de usuario y accesibilidad

La facilidad de uso será un requisito obligatorio, no un detalle
estético.

EcoVision deberá ser especialmente accesible para adultos mayores y
personas con poca experiencia tecnológica.

### Página principal ciudadana

Tendrá tres acciones principales:

1.  **Reportar basura.**
2.  **Ver mapa ambiental.**
3.  **Ayudar a mi comunidad.**

No se mostrarán estadísticas complejas ni herramientas administrativas
en esta pantalla.

### Flujo para reportar

1.  Seleccionar qué tipo de problema encontró.
2.  Tomar una fotografía o cargar una existente.
3.  Confirmar la ubicación.
4.  Enviar el reporte.

La descripción será opcional.

### Requisitos de accesibilidad

-   Diseño mobile-first.
-   Aplicación web progresiva (PWA).
-   Botones grandes y fáciles de identificar.
-   Textos claros y cotidianos.
-   Tamaño de texto base de aproximadamente 16 a 18 píxeles.
-   Contraste adecuado, siguiendo WCAG 2.2 AA.
-   Navegación sencilla y consistente.
-   Formularios cortos.
-   Mensajes de error comprensibles.
-   Compatibilidad con lectores de pantalla y navegación por teclado.
-   Alternativa al uso del GPS.
-   Alternativa al uso de la cámara.
-   Opción para aumentar el tamaño del texto.

Se mantendrán dos experiencias diferenciadas:

**Portal ciudadano:** simple, directo y visual.

**Panel administrativo:** detallado, con filtros, estadísticas,
moderación y seguimiento.

## 7. Arquitectura de software

Se utilizará una arquitectura hexagonal (Ports and Adapters),
complementada con principios de Domain-Driven Design.

La implementación inicial será un monolito modular. El motor de
inteligencia artificial estará separado del backend principal para
facilitar su evolución.

### Tecnologías propuestas

  Componente                   Tecnología
  ---------------------------- -----------------------------------
  Backend                      Python + FastAPI
  Frontend                     React + TypeScript
  Estilos                      Tailwind CSS
  Base de datos                PostgreSQL + PostGIS
  ORM                          SQLAlchemy
  Migraciones                  Alembic
  Mapas                        MapLibre GL JS
  Inteligencia artificial      PyTorch + YOLO + OpenCV
  Almacenamiento de imágenes   MinIO o almacenamiento compatible
  Contenedores                 Docker
  Pruebas                      Pytest + Vitest
  Control de versiones         Git + GitHub

Las tecnologías son decisiones iniciales sujetas a una validación
técnica antes de implementarlas.

### Módulos del backend

-   Identity.
-   Community Reports.
-   Community Validation.
-   Detection.
-   Geospatial.
-   Environmental.
-   Monitoring.
-   Interventions.
-   Notifications.
-   Analytics.

Cada módulo deberá mantener sus responsabilidades y límites de dominio.

## 8. Modelo inicial de estados de un reporte

1.  Nuevo reporte.
2.  En verificación.
3.  Punto crítico confirmado.
4.  En intervención.
5.  Pendiente de verificar limpieza.
6.  Solucionado.
7.  Rechazado o duplicado, cuando corresponda.

Los cambios de estado deberán respetar reglas de negocio y conservar un
historial auditable.

## 9. Seguridad, privacidad y confiabilidad

-   No publicar información personal de los ciudadanos.
-   Solicitar permisos de ubicación y cámara de forma contextual.
-   Proteger las fotografías y los datos almacenados.
-   Aplicar mecanismos contra spam y reportes automatizados.
-   Detectar posibles reportes duplicados.
-   Evitar la publicación innecesaria de rostros o datos personales.
-   Proteger las operaciones administrativas mediante autenticación y
    autorización.
-   Mantener trazabilidad de las modificaciones.
-   Respetar las licencias y condiciones de uso de las fuentes externas.
-   No utilizar cámaras privadas o sistemas de videovigilancia sin
    autorización expresa.
-   No presentar detecciones de IA como hechos confirmados.

## 10. Alcance del producto mínimo viable (MVP)

La primera versión no intentará desarrollar todas las funcionalidades
simultáneamente.

Su objetivo será demostrar que EcoVision puede recibir reportes reales,
ubicarlos geográficamente y permitir que la comunidad participe en su
seguimiento.

### Funcionalidades del MVP

1.  Página principal ciudadana.
2.  Registro de reportes con fotografía.
3.  Captura o selección de ubicación.
4.  Almacenamiento de información en PostgreSQL/PostGIS.
5.  Mapa ambiental interactivo.
6.  Consulta de reportes y sus estados.
7.  Confirmaciones ciudadanas.
8.  Panel administrativo básico.
9.  Gestión de estados e historial.

La inteligencia artificial avanzada, la integración satelital y las
analíticas más complejas se incorporarán en fases posteriores.

## 11. Fases de desarrollo

### Fase 1. Investigación y planificación

Validación de fuentes, requisitos, arquitectura, riesgos y diseño de
experiencia.

### Fase 2. Infraestructura y backend

Configuración del proyecto, base de datos espacial, autenticación y
estructura modular.

### Fase 3. Portal ciudadano

Desarrollo del flujo de reportes, fotografías y geolocalización.

### Fase 4. Mapa y participación

Mapa ambiental, confirmaciones, historial y panel de moderación.

### Fase 5. Inteligencia artificial

Preparación del conjunto de datos, entrenamiento, evaluación e
integración del modelo.

### Fase 6. Integración geográfica

Conexión con fuentes públicas, análisis territorial e información
satelital.

### Fase 7. Intervenciones y analítica

Seguimiento de limpiezas, reincidencia, notificaciones e indicadores.

### Fase 8. Despliegue y piloto

Pruebas con usuarios reales en Tejelo, evaluación y mejoras antes de
ampliar a otros barrios de Medellín.

## 12. Criterios de éxito

EcoVision deberá demostrar que:

-   Una persona puede realizar un reporte sin dificultades.
-   Los reportes quedan correctamente geolocalizados.
-   Los ciudadanos pueden consultar y verificar situaciones.
-   Los administradores pueden gestionar los reportes.
-   Los estados y las intervenciones conservan un historial.
-   El mapa representa correctamente la información.
-   La interfaz es comprensible para personas con poca experiencia
    tecnológica.
-   La inteligencia artificial aporta información útil y medible cuando
    se integre.
-   Las fuentes externas están documentadas y se utilizan legalmente.

## 13. Principios de desarrollo

1.  No implementar funcionalidades sin definir primero su propósito.
2.  No inventar APIs, fuentes de datos ni servicios externos.
3.  Mantener la arquitectura hexagonal y los límites de los módulos.
4.  Evitar microservicios prematuros.
5.  Documentar decisiones arquitectónicas.
6.  Implementar pruebas para las reglas de negocio.
7.  No avanzar a una nueva fase sin validar la anterior.
8.  Priorizar seguridad, accesibilidad y calidad.
9.  Mantener el código modular, mantenible y documentado.
10. Desarrollar una solución útil para la comunidad, no solamente una
    demostración tecnológica.

## 14. Visión a futuro

EcoVision Medellín aspira a convertirse en una herramienta de
colaboración ambiental que permita a ciudadanos, organizaciones y
entidades comprender mejor los problemas relacionados con los residuos y
contribuir a la recuperación de los espacios públicos.

La plataforma podrá evolucionar desde Tejelo hacia otros barrios y
comunas de Medellín y, posteriormente, hacia los municipios del Valle de
Aburrá.

**EcoVision Medellín: tecnología para identificar problemas, conectar
comunidades y recuperar espacios.**
