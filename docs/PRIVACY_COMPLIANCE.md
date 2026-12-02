# Privacidad y cumplimiento legal — EcoVision Medellín

**Fase:** 1 · **Estado:** borrador técnico, **no es asesoría legal** · **Fecha:** 2026-11-17
Este documento recoge las obligaciones identificadas en fuentes públicas y las medidas técnicas propuestas. **Un abogado con experiencia en protección de datos en Colombia debe validarlo antes de tratar cualquier dato personal real** (puerta G4). Responsable del tratamiento: decidido (DP-5, §2).

---

## 1. Marco normativo identificado

| Norma | Relevancia para EcoVision | Estado de la verificación |
|---|---|---|
| **Ley 1581 de 2012** (régimen general de protección de datos personales) | Principios, autorización del titular, derechos (conocer, actualizar, rectificar, suprimir, revocar), deberes del responsable y del encargado, datos sensibles y de menores, transferencias internacionales (art. 26). | Conocida. Hay que validar su aplicación concreta. |
| **Decreto 1377 de 2013**, compilado en el **Decreto 1074 de 2015** | Política de tratamiento obligatoria, aviso de privacidad, autorización y contrato de transmisión con encargados. | Conocida. Hay que validar la vigencia de cada artículo. |
| **Decreto 090 de 2018** (Registro Nacional de Bases de Datos, RNBD) | La inscripción solo es obligatoria para sociedades y entidades sin ánimo de lucro con activos superiores a 100.000 UVT y para personas jurídicas públicas. **Las personas naturales están excluidas**, pero deben cumplir los demás deberes del responsable. | Verificado en fuentes secundarias (SIC citada). Confirmar que sigue vigente. |
| **Circular Externa SIC 005 de 2017** (modificada por la 008 de 2017) | Lista de países con nivel adecuado de protección para transferencias internacionales. En 2017 incluía a Estados Unidos y a los Estados de la UE. | Verificado para 2017. **La lista vigente está por confirmar.** Afecta la elección del hosting (ADR-0013). |
| Normativa de residuos (Decreto 1077 de 2015 sobre aseo; Resolución 0472 de 2017 modificada por la 1257 de 2021 sobre RCD) | Solo se usa para alinear las categorías y los mensajes. EcoVision **no** presta el servicio de aseo ni sustituye canales oficiales. | Parcial (ver DOMAIN_MODEL §2.1.1). |

## 2. Responsable del tratamiento (DP-5, decidido el 2026-11-17)

**Decisión: opción A. El promotor del proyecto, como persona natural, es el responsable del tratamiento.**

Implicaciones que hay que atender antes de la puerta G4:
- **Responsabilidad personal** ante la SIC y los titulares por el cumplimiento de la Ley 1581.
- **RNBD:** según el Decreto 090 de 2018 (fuentes secundarias que citan a la SIC), las personas naturales no están obligadas a inscribir bases de datos. **Sí** deben cumplir los demás deberes del responsable. Confirmarlo con asesoría legal.
- **Identificación pública:** la política de tratamiento debe identificar al responsable y un canal de contacto. Recomendación: usar un **correo exclusivo del proyecto** y una dirección de notificaciones que el promotor esté dispuesto a publicar, en lugar de datos personales de uso diario.
- **Encargados:** con el hosting (etapa 2) y cualquier proveedor que reciba datos hará falta un contrato o acuerdo de transmisión.
- **Evolución:** si el proyecto crece o se firman convenios, se puede valorar trasladar la responsabilidad a una entidad (opción B o C). Habría que actualizar la política e informar a los titulares.

Opciones evaluadas (se conservan como referencia):

| Opción | Ventajas | Desventajas |
|---|---|---|
| **A. Persona natural promotora** | Inmediata, sin trámites de constitución. No está obligada a inscribirse en el RNBD (Decreto 090/2018). | La responsabilidad legal recae personalmente sobre ella. Menor credibilidad institucional para alianzas. |
| **B. Entidad sin ánimo de lucro** creada para el proyecto | Separa la responsabilidad personal, facilita convenios y donaciones, y da continuidad. | Costes y tiempos de constitución, más obligaciones contables y tributarias. |
| **C. Organización aliada existente** (universidad, ONG, JAC) como responsable, con EcoVision como encargado | Respaldo institucional desde el inicio. | Depende de un acuerdo formal. Las decisiones de datos quedan en manos del aliado. |

Sea cual sea la opción, hay que publicar antes del lanzamiento: **política de tratamiento**, **aviso de privacidad**, **canal de consultas y reclamos** y **términos de uso**.

## 3. Inventario de datos personales (minimización)

| Dato | ¿Personal? | Finalidad | Visibilidad | Retención propuesta **[H]** |
|---|---|---|---|---|
| Fotografía del reporte | Puede contener rostros, placas o fachadas identificables | Evidencia del problema | Moderadores. Público solo tras moderación (ADR-0011) | Mientras el reporte o punto esté activo + N meses. Política pendiente (Q-14). |
| Ubicación exacta del reporte | Puede revelar dónde estuvo una persona | Ubicar el problema | Solo moderadores. El público ve la ubicación aproximada | Igual que la foto |
| `reporter_token` | Seudónimo | Que quien reportó añada evidencia | Solo se guarda su hash | Igual que el reporte |
| `device_id` (aleatorio, generado por la PWA) | Seudónimo | Antiabuso | Interno, hasheado | Corta (p. ej., 90 días) |
| IP | Dato personal | Antiabuso y seguridad | Interno, hash con sal rotativa | Corta (p. ej., 30 días) |
| Email y nombre del personal | Dato personal | Autenticación y auditoría | Interno | Mientras dure la relación + periodo de auditoría |
| Descripción libre | Puede contener datos personales escritos por el ciudadano | Contexto | Moderadores. Público tras moderación | Igual que el reporte |

**No se recogen:** nombre, documento, teléfono ni correo de quien reporta; ubicación de quien consulta el mapa; huellas del navegador; cookies de terceros ni analítica de terceros. Tampoco datos de casos de animales muertos (RN-32). El mapa base autoalojado (ADR-0014) evita que un servicio de teselas de terceros reciba la IP y la zona que consulta cada ciudadano.

## 4. Medidas técnicas y organizativas

Detalladas en `ARCHITECTURE.md` §9 y ADR-0011. En resumen: reportes sin registro, ubicación pública aproximada, recodificación de fotos sin EXIF, publicación tras moderación, buckets privados, URL prefirmadas de corta duración, hash de IP y dispositivo, auditoría append-only, RBAC territorial, TOTP para administradores, TLS, copias de seguridad cifradas y retenciones con purga automática.

**Procedimientos que hay que documentar antes del lanzamiento:**
1. Atención de consultas y reclamos de titulares, dentro de los plazos legales que confirme la revisión legal.
2. Solicitud de retirar una foto en la que aparece una persona (desenfoque o eliminación). Herramienta lista: «Desenfocar y volver a publicar» en el panel reemplaza la versión pública; «Retirar publicación» la quita (ADR-0011). Falta documentar el procedimiento y sus plazos.
3. Gestión de incidentes de seguridad y comunicación a la SIC y a los titulares cuando proceda.
4. Contratos de transmisión con los encargados (proveedor de hosting y de almacenamiento).
5. Evaluación de la transferencia o transmisión internacional según el país del hosting.

## 5. Términos de uso (DP-7 decidido el 2026-11-17; redacción final sujeta a revisión legal)

- **Licencia de las fotos y descripciones aportadas:** quien reporta otorga una licencia **CC BY 4.0** para publicar la foto moderada, con atribución genérica "Comunidad EcoVision".
- **Consentimiento para entrenar la IA:** casilla separada, opcional, no premarcada y revocable con el `reporter_token`. Sin consentimiento, la foto no entra en ningún dataset (RN-33).
- **Animales muertos (DP-8):** EcoVision no recoge datos de estos casos; solo orienta al canal oficial.
- **Datos abiertos:** si en el futuro se publica un dataset, se publica solo con fotos anonimizadas y consentidas.
- **Aviso de que EcoVision no es un canal de emergencias** y no garantiza que una entidad intervenga (UX §9).
- **Prohibición de subir fotos centradas en personas** o con intención de exponerlas.

## 6. Criterios de salida (go/no-go) antes de tratar datos reales

- [x] Responsable del tratamiento definido formalmente (DP-5: persona natural promotora).
- [ ] Correo exclusivo del proyecto y dirección de notificaciones definidos para la política.
- [ ] Política de tratamiento, aviso de privacidad y términos de uso revisados por un abogado y publicados.
- [ ] Hosting elegido con su análisis de transferencia o transmisión internacional (ADR-0013).
- [ ] Retenciones definidas y purgas automatizadas con tests. *Parcial (2026-12-01):* el worker borra el hash de IP a los 30 días y el de dispositivo a los 90 en reportes, aportes y sesiones (`bootstrap/retention.py`, con test), además de las claves de idempotencia vencidas. Faltan fotos, ubicación exacta y reportes, que dependen de Q-14. El hash de IP del personal en la auditoría se conserva con ella, porque es append-only.
- [ ] Procedimientos del §4 documentados y con responsable asignado.
- [ ] Prueba de restauración de copias de seguridad.
- [ ] Revisión de seguridad (OWASP ASVS nivel 1 como referencia mínima) sin hallazgos críticos abiertos.

## Referencias consultadas

- Decreto 090 de 2018: https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=85039 · resumen: https://www.bu.com.co/es/insights/noticias/empresas-bajo-la-lupa-de-la-sic-para-el-registro-de-bases-de-datos
- Circular Externa SIC 005 de 2017: https://www.bu.com.co/es/insights/noticias/circular-externa-005-del-10082017 · https://www.hklaw.com/en/insights/publications/2017/08/cambios-en-la-transferencia-de-datos-personales-a · Circular 008 de 2017: https://normativa.colpensiones.gov.co/colpens/docs/circular_superindustria_0008_2017.htm
