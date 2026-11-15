import { Link } from 'react-router'
import { useSesion } from '../sesion.tsx'
import { TarjetaMateria } from '../mapa/NodoMateria.tsx'
import { BarraSuperior, Resaltado } from '../ui.tsx'

// Página de presentación (/).
export function Landing() {
  const { usuario } = useSesion()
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
        <section className="mx-auto grid max-w-[1080px] grid-cols-[1.1fr_0.9fr] items-center gap-12 px-10 pt-16 pb-10 max-[960px]:grid-cols-1 max-[960px]:px-6 max-[960px]:py-10">
          <div>
            <h1 className="m-0 mb-4 text-[44px] leading-[1.15] font-extrabold tracking-[-0.035em]">
              Sabé qué podés <Resaltado>cursar</Resaltado>
            </h1>
            <p className="m-0 mb-7 max-w-[42ch] text-[18px] text-texto-secundario">
              Mirás el plan de LCC marcado como con resaltador, cargás las notas de lo que ya aprobaste y el
              mapa te muestra qué materias tenés habilitadas.
            </p>
            <div className="flex flex-wrap items-center gap-3.5">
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

          <div
            className="grid grid-cols-2 justify-items-center gap-4 [&_.nodo-materia]:-mb-10! [&_.nodo-materia]:h-[calc(var(--mapa-nodo-alto)*0.78)]! [&_.nodo-materia]:w-[calc(var(--mapa-nodo-ancho)*0.78)]! [&_.nodo-materia]:origin-top! [&_.nodo-materia]:[transform:scale(0.78)]! [&_.nodo-materia_button]:px-2! [&_.nodo-materia_button]:py-1! [&_.nodo-materia_button]:text-[11px]! [&_.nodo-materia_p]:text-[13px]!"
            aria-label="Leyenda de estados de materias"
          >
            <TarjetaMateria nombre="Álgebra Lineal" estado="bloqueada" />
            <TarjetaMateria nombre="Programación II" estado="cursable" />
            <TarjetaMateria nombre="Análisis Matemático I" estado="regular" />
            <TarjetaMateria nombre="Programación I" estado="aprobada" nota={8} />
            <p className="col-span-full mt-2 text-center text-[12px] text-texto-secundario">
              Leyenda viva · bloqueada · cursable · regular · aprobada
            </p>
          </div>
        </section>

        <section className="mx-auto mt-6 max-w-[1080px] px-10 pt-10 pb-[72px]">
          <h2 className="m-0 mb-7 text-[28px] tracking-[-0.03em]">
            Cómo <Resaltado color="azul">funciona</Resaltado>
          </h2>
          <div className="grid grid-cols-[repeat(3,1fr)] gap-5 max-[960px]:grid-cols-1">
            <article className="rounded-2xl border border-borde bg-superficie px-[22px] pt-[22px] pb-6 shadow-card">
              <span className="mb-2.5 inline-block text-[13px] font-bold text-resaltador-violeta">
                Paso 1
              </span>
              <h3 className="m-0 mb-2 text-[18px]">Creás tu usuario</h3>
              <p className="m-0 text-[14px] text-texto-secundario">
                Una cuenta liviana con email y contraseña para guardar tu avance entre sesiones.
              </p>
            </article>
            <article className="rounded-2xl border border-borde bg-superficie px-[22px] pt-[22px] pb-6 shadow-card">
              <span className="mb-2.5 inline-block text-[13px] font-bold text-resaltador-violeta">
                Paso 2
              </span>
              <h3 className="m-0 mb-2 text-[18px]">Cargás tus notas</h3>
              <p className="m-0 text-[14px] text-texto-secundario">
                Marcás regulares y aprobadas por cuatrimestre. Podés cargar la nota o dejar “aprobada sin
                nota”.
              </p>
            </article>
            <article className="rounded-2xl border border-borde bg-superficie px-[22px] pt-[22px] pb-6 shadow-card">
              <span className="mb-2.5 inline-block text-[13px] font-bold text-resaltador-violeta">
                Paso 3
              </span>
              <h3 className="m-0 mb-2 text-[18px]">El mapa te guía</h3>
              <p className="m-0 text-[14px] text-texto-secundario">
                Se resaltan las materias cursables según correlativas. Explorás el plan como un papel marcado
                a mano.
              </p>
            </article>
          </div>
        </section>

        <p className="mx-auto mt-0 mb-16 max-w-[1080px] px-10 text-[14px] text-texto-secundario">
          <strong className="text-texto">Por ahora está disponible LCC</strong> (Licenciatura en Ciencias de
          la Computación, plan TO 2024). Otras carreras pueden sumarse después.
        </p>
      </main>
    </>
  )
}
