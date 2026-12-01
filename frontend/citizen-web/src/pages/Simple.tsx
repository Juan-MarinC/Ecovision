import { ReportLookupForm } from "../components/ReportLookupForm";
import { Alert, Heading, LinkButton } from "../components/ui";

/** RN-32: un animal muerto no es un residuo; puede ser la mascota de un vecino. Solo se orienta:
 * no se guarda foto, ubicación ni registro. El canal de recolección está sin confirmar (T-1.19),
 * por eso no se muestra ningún número no verificado. */
export function DeadAnimal() {
  return (
    <div className="space-y-5">
      <Heading>Encontraste un animal en la calle</Heading>
      <p className="text-lg">
        Sentimos que tengas que ver esto. Puede ser la mascota de alguna familia del barrio, así que te contamos cómo avisar.
      </p>
      <Alert kind="info">
        <strong>Si el animal está herido o atropellado y sigue vivo:</strong> llama a la línea <strong>123</strong>. La Alcaldía atiende
        animales heridos, lesionados o maltratados.
      </Alert>
      <p className="text-lg">
        <strong>Si el animal murió:</strong> avisa a la empresa de aseo de tu municipio. Estamos confirmando el canal oficial para
        indicártelo aquí.
      </p>
      <p className="text-lg">Si lleva collar o placa, quizá puedas avisar a su familia.</p>
      <p className="text-base text-muted">EcoVision no guarda fotos ni ubicaciones de estos casos.</p>
      <LinkButton to="/inicio">Volver al inicio</LinkButton>
    </div>
  );
}

export function NotFound() {
  return (
    <div className="space-y-5">
      <Heading lead="Puede que el enlace esté incompleto o que la página ya no exista.">No encontramos esta página</Heading>
      <LinkButton to="/" variant="primary">Ir a la portada</LinkButton>
    </div>
  );
}

/** «Mi reporte»: consultar un reporte con el código que se recibe al enviarlo. */
export function Consult() {
  return (
    <div className="space-y-8">
      <ReportLookupForm title="Mira cómo va tu reporte" level={1} />
      <p className="note">¿Perdiste el código? Sin cuenta no podemos recuperarlo, pero puedes buscar el lugar en el mapa del barrio.</p>
      <LinkButton to="/mapa">Buscar en el mapa</LinkButton>
    </div>
  );
}
