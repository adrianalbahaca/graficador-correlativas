import { Link } from 'react-router'
import { useAuth } from '../auth/useAuth.ts'
import { BarraSuperior } from '../components/BarraSuperior.tsx'
import { Resaltado } from '../components/Resaltado.tsx'
import { TarjetaMateria } from '../components/TarjetaMateria.tsx'
import './landing.css'

// Página de presentación (/).
export function Landing() {
  const { usuario } = useAuth()
  return (
    <>
      <BarraSuperior>
        {usuario ? (
          <Link className="btn btn--ghost btn--sm" to="/mapa">
            Ir a mi mapa
          </Link>
        ) : (
          <Link className="btn btn--ghost btn--sm" to="/ingresar">
            Ingresar
          </Link>
        )}
      </BarraSuperior>

      <main>
        <section className="landing-hero">
          <div>
            <h1>
              Sabé qué podés <Resaltado>cursar</Resaltado>
            </h1>
            <p className="sub">
              Mirás el plan de LCC marcado como con resaltador, cargás las notas de lo que ya aprobaste y el
              mapa te muestra qué materias tenés habilitadas.
            </p>
            <div className="cta-row">
              {usuario ? (
                <Link className="btn btn--primary" to="/mapa">
                  Ir a mi mapa
                </Link>
              ) : (
                <>
                  <Link className="btn btn--primary" to="/ingresar?modo=crear">
                    Crear cuenta
                  </Link>
                  <Link className="btn btn--secondary" to="/ingresar">
                    Ya tengo cuenta
                  </Link>
                </>
              )}
            </div>
          </div>

          <div className="mini-legend" aria-label="Leyenda de estados de materias">
            <TarjetaMateria nombre="Álgebra Lineal" estado="bloqueada" />
            <TarjetaMateria nombre="Programación II" estado="cursable" />
            <TarjetaMateria nombre="Análisis Matemático I" estado="regular" />
            <TarjetaMateria nombre="Programación I" estado="aprobada" nota={8} />
            <p className="mini-caption">Leyenda viva · bloqueada · cursable · regular · aprobada</p>
          </div>
        </section>

        <section className="steps">
          <h2>
            Cómo <Resaltado color="azul">funciona</Resaltado>
          </h2>
          <div className="steps-grid">
            <article className="step-card">
              <span className="step-num">Paso 1</span>
              <h3>Creás tu usuario</h3>
              <p>Una cuenta liviana con email y contraseña para guardar tu avance entre sesiones.</p>
            </article>
            <article className="step-card">
              <span className="step-num">Paso 2</span>
              <h3>Cargás tus notas</h3>
              <p>
                Marcás regulares y aprobadas por cuatrimestre. Podés cargar la nota o dejar “aprobada sin
                nota”.
              </p>
            </article>
            <article className="step-card">
              <span className="step-num">Paso 3</span>
              <h3>El mapa te guía</h3>
              <p>
                Se resaltan las materias cursables según correlativas. Explorás el plan como un papel marcado
                a mano.
              </p>
            </article>
          </div>
        </section>

        <p className="note-lcc">
          <strong>Por ahora está disponible LCC</strong> (Licenciatura en Ciencias de la Computación, plan TO
          2024). Otras carreras pueden sumarse después.
        </p>
      </main>
    </>
  )
}
