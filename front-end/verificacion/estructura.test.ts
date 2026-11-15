/**
 * CA-50, CA-51, CA-53 (front), CA-60, CA-63, D9 y D14 revisados sobre los archivos reales.
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import ts from 'typescript'
import { describe, expect, it } from 'vitest'

const FRONT = join(__dirname, '..')
const SRC = join(FRONT, 'src')

function archivos(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const ruta = join(dir, n)
    return statSync(ruta).isDirectory() ? archivos(ruta) : [ruta]
  })
}

const TODOS = archivos(SRC).map((a) => relative(SRC, a).replaceAll('\\', '/'))
const SIN_PRUEBAS = TODOS.filter((a) => !/\.test\.tsx?$/.test(a))

describe('CA-50 / CA-51: estructura de §3.1', () => {
  it('como mucho 28 archivos sin contar pruebas', () => {
    expect(SIN_PRUEBAS.length).toBeLessThanOrEqual(28)
  })
  it('exactamente la estructura de §3.1 (más vite-env.d.ts)', () => {
    expect([...SIN_PRUEBAS].sort()).toEqual(
      [
        'App.tsx',
        'api.ts',
        'dominio/carreras.ts', // paquete E (§12.9)
        'dominio/codigos.ts',
        'dominio/notas.ts',
        'dominio/reglas.ts',
        'dominio/tipos.ts',
        'estilos.css',
        'main.tsx',
        'mapa/Grafo.tsx',
        'mapa/NodoMateria.tsx',
        'mapa/layout.ts',
        'notas/Modales.tsx',
        'notas/PanelNotas.tsx',
        'notas/useProgreso.ts',
        'paginas/Ingresar.tsx',
        'paginas/Landing.tsx',
        'paginas/MapaPagina.tsx',
        'sesion.tsx',
        'tema.tsx',
        'ui.tsx',
        'vite-env.d.ts',
      ].sort(),
    )
  })
  it('no existe src/assets', () => expect(existsSync(join(SRC, 'assets'))).toBe(false))
})

describe('CA-60: Tailwind y un solo archivo de estilos', () => {
  const pkg = JSON.parse(readFileSync(join(FRONT, 'package.json'), 'utf-8'))
  it('dependencias', () => {
    const deps = { ...pkg.dependencies, ...pkg.devDependencies }
    expect(deps.tailwindcss).toBeTruthy()
    expect(deps['@tailwindcss/vite']).toBeTruthy()
    expect(deps['prettier-plugin-tailwindcss']).toBeTruthy()
  })
  it('solo src/estilos.css', () => {
    expect(TODOS.filter((a) => a.endsWith('.css'))).toEqual(['estilos.css'])
  })
  it('D9: Preflight sigue apagado (solo theme y utilities)', () => {
    const css = readFileSync(join(SRC, 'estilos.css'), 'utf-8')
    expect(css).toMatch(/tailwindcss\/theme\.css/)
    expect(css).toMatch(/tailwindcss\/utilities\.css/)
    expect(css).not.toMatch(/tailwindcss\/preflight\.css/)
    expect(css).not.toMatch(/@import ['"]tailwindcss['"]/)
  })
})

describe('CA-63: sin colores sueltos en el JSX', () => {
  it('ningún #hex en .tsx ni .ts de src (fuera de pruebas)', () => {
    const hallazgos = SIN_PRUEBAS.filter((a) => /\.tsx?$/.test(a)).flatMap((a) =>
      readFileSync(join(SRC, a), 'utf-8')
        .split('\n')
        .map((l, i) => [a, i + 1, l] as const)
        .filter(([, , l]) => /#[0-9a-fA-F]{3,8}\b/.test(l) || /\b(rgba?|hsla?|oklch)\(/.test(l)),
    )
    expect(hallazgos).toEqual([])
  })
})

describe('D14: sin pantalla /admin/planes ni /api/planes', () => {
  it('no aparece en el código del front', () => {
    for (const a of SIN_PRUEBAS) {
      const t = readFileSync(join(SRC, a), 'utf-8')
      expect(t, a).not.toMatch(/\/admin|\/api\/planes|esAdmin|es_admin/)
    }
  })
})

describe('CA-53 (front): JSDoc en todo lo exportado y sin any', () => {
  const faltan: string[] = []
  const conAny: string[] = []
  for (const a of SIN_PRUEBAS.filter((x) => /\.tsx?$/.test(x) && !x.endsWith('.d.ts'))) {
    const texto = readFileSync(join(SRC, a), 'utf-8')
    const fuente = ts.createSourceFile(a, texto, ts.ScriptTarget.Latest, true)
    const tieneJsdoc = (n: ts.Node) => ts.getJSDocCommentsAndTags(n).length > 0
    fuente.forEachChild((n) => {
      const exportado =
        ts.canHaveModifiers(n) && ts.getModifiers(n)?.some((m) => m.kind === ts.SyntaxKind.ExportKeyword)
      const esFuncion = ts.isFunctionDeclaration(n) || ts.isClassDeclaration(n)
      const esConstFuncion =
        ts.isVariableStatement(n) &&
        n.declarationList.declarations.some(
          (d) =>
            d.initializer && (ts.isArrowFunction(d.initializer) || ts.isFunctionExpression(d.initializer)),
        )
      if (exportado && (esFuncion || esConstFuncion) && !tieneJsdoc(n)) {
        const nombre = ts.isFunctionDeclaration(n) || ts.isClassDeclaration(n) ? n.name?.text : 'const'
        faltan.push(`${a}: ${nombre}`)
      }
    })
    const visitar = (n: ts.Node) => {
      if (n.kind === ts.SyntaxKind.AnyKeyword)
        conAny.push(`${a}:${fuente.getLineAndCharacterOfPosition(n.pos).line + 1}`)
      n.forEachChild(visitar)
    }
    visitar(fuente)
  }
  it('funciones, hooks, componentes y clases exportados tienen JSDoc', () => expect(faltan).toEqual([]))
  it('sin any', () => expect(conAny).toEqual([]))
  it('cada función exportada de reglas.ts cita el TAD', () => {
    const texto = readFileSync(join(SRC, 'dominio/reglas.ts'), 'utf-8')
    const ops = [
      'cumpleEstado',
      'requeridasPor',
      'dependientesDe',
      'faltantes',
      'cumple',
      'mensaje',
      'inconsistencias',
      'esValido',
      'estadoVisual',
      'aplicar',
      'previsualizar',
      'armarPlan',
    ]
    const sinRef = ops.filter((op) => {
      const i = texto.indexOf(`export function ${op}(`)
      if (i < 0) return true
      const doc = texto.slice(texto.lastIndexOf('/**', i), i)
      return !/tad\.md|TAD §/.test(doc)
    })
    expect(sinRef).toEqual([])
  })
})
