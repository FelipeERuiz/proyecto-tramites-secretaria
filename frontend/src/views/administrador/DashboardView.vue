<template>
  <div>
    <div class="mb-6">
      <h1 class="text-h5">Administración</h1>
      <p class="text-body-2 text-grey">Gestión de usuarios y tipos de trámite</p>
    </div>

    <v-card class="mb-4">
      <v-tabs v-model="tabActiva" color="primary" grow>
        <v-tab value="funcionarios"><v-icon start icon="mdi-shield-account" />Funcionarios</v-tab>
        <v-tab value="ciudadanos"><v-icon start icon="mdi-account-group" />Ciudadanos</v-tab>
        <v-tab value="tipos"><v-icon start icon="mdi-folder-cog" />Tipos de trámite</v-tab>
      </v-tabs>
    </v-card>

    <div class="d-flex justify-end mb-4">
      <v-btn v-if="tabActiva === 'funcionarios'" color="primary" prepend-icon="mdi-account-plus" @click="dialogNuevoFuncionario = true">Nuevo funcionario</v-btn>
      <v-btn v-else-if="tabActiva === 'ciudadanos'" color="primary" prepend-icon="mdi-account-plus" @click="dialogNuevoCiudadano = true">Nuevo ciudadano</v-btn>
      <v-btn v-else color="primary" prepend-icon="mdi-plus" @click="abrirNuevoTipo">Nuevo tipo</v-btn>
    </div>

    <div v-if="loading" class="text-center py-8">
      <v-progress-circular indeterminate color="primary" />
    </div>

    <!-- Funcionarios -->
    <v-card v-else-if="tabActiva === 'funcionarios'">
      <v-table hover>
        <thead>
          <tr><th>Nombre</th><th>Email</th><th>Área</th><th>Tipos</th><th>Estado</th><th>Acciones</th></tr>
        </thead>
        <tbody>
          <tr v-if="funcionarios.length === 0"><td colspan="6" class="text-center text-grey pa-6">No hay funcionarios registrados.</td></tr>
          <tr v-for="f in funcionarios" :key="f.id">
            <td>{{ f.nombre }} {{ f.apellido }}</td>
            <td>{{ f.email }}</td>
            <td>{{ f.area || '—' }}</td>
            <td>
              <div class="d-flex flex-wrap gap-1">
                <v-chip v-for="t in f.tipos_tramite" :key="t.id" size="x-small" color="info">{{ t.nombre }}</v-chip>
                <span v-if="!f.tipos_tramite?.length" class="text-caption text-grey">Sin tipos</span>
              </div>
            </td>
            <td><v-chip :color="f.activo ? 'success' : 'error'" size="small">{{ f.activo ? 'Activo' : 'Inactivo' }}</v-chip></td>
            <td>
              <v-btn size="small" color="info" variant="text" icon="mdi-tag-multiple" @click="abrirTipos(f)" />
              <v-btn v-if="f.activo" size="small" color="error" variant="text" icon="mdi-account-off" @click="confirmarBaja(f)" />
              <v-btn v-else size="small" color="success" variant="text" icon="mdi-account-check" @click="reactivar(f)" />
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Ciudadanos -->
    <v-card v-else-if="tabActiva === 'ciudadanos'">
      <v-table hover>
        <thead>
          <tr><th>Nombre</th><th>DNI</th><th>Email</th><th>Teléfono</th><th>Estado</th></tr>
        </thead>
        <tbody>
          <tr v-if="ciudadanos.length === 0"><td colspan="5" class="text-center text-grey pa-6">No hay ciudadanos registrados.</td></tr>
          <tr v-for="c in ciudadanos" :key="c.id">
            <td>{{ c.nombre }} {{ c.apellido }}</td>
            <td>{{ c.dni }}</td>
            <td>{{ c.email }}</td>
            <td>{{ c.telefono || '—' }}</td>
            <td><v-chip :color="c.activo !== false ? 'success' : 'error'" size="small">{{ c.activo !== false ? 'Activo' : 'Inactivo' }}</v-chip></td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Tipos de trámite (CU16) -->
    <v-card v-else>
      <v-table hover>
        <thead>
          <tr><th>Nombre</th><th>Descripción</th><th>Estado</th><th>Acciones</th></tr>
        </thead>
        <tbody>
          <tr v-if="tiposTramite.length === 0"><td colspan="4" class="text-center text-grey pa-6">No hay tipos de trámite registrados.</td></tr>
          <tr v-for="t in tiposTramite" :key="t.id">
            <td>{{ t.nombre }}</td>
            <td>{{ t.descripcion || '—' }}</td>
            <td><v-chip :color="t.activo ? 'success' : 'error'" size="small">{{ t.activo ? 'Activo' : 'Inactivo' }}</v-chip></td>
            <td>
              <v-btn size="small" color="primary" variant="text" icon="mdi-pencil" @click="abrirEditarTipo(t)" />
              <v-btn v-if="t.activo" size="small" color="error" variant="text" icon="mdi-eye-off" @click="toggleTipo(t)" />
              <v-btn v-else size="small" color="success" variant="text" icon="mdi-eye" @click="toggleTipo(t)" />
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Diálogo Nuevo Funcionario -->
    <v-dialog v-model="dialogNuevoFuncionario" max-width="500">
      <v-card class="pa-4">
        <v-card-title>Registrar nuevo funcionario</v-card-title>
        <v-card-text>
          <v-row dense>
            <v-col cols="6"><v-text-field v-model="nuevoFunc.nombre" label="Nombre" /></v-col>
            <v-col cols="6"><v-text-field v-model="nuevoFunc.apellido" label="Apellido" /></v-col>
          </v-row>
          <v-text-field v-model="nuevoFunc.email" label="Email" type="email" />
          <v-text-field v-model="nuevoFunc.area" label="Área" />
          <v-text-field v-model="nuevoFunc.fecha_nacimiento" label="Fecha de nacimiento" type="date" />
          <v-text-field v-model="nuevoFunc.username" label="Nombre de usuario" />
          <v-text-field v-model="nuevoFunc.password" label="Contraseña" type="password" />
          <v-alert v-if="errorFunc" type="error" variant="tonal" density="compact">{{ errorFunc }}</v-alert>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialogNuevoFuncionario = false">Cancelar</v-btn>
          <v-btn color="primary" :loading="loadingCrear" @click="crearFuncionario">Crear</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Diálogo Nuevo Ciudadano -->
    <v-dialog v-model="dialogNuevoCiudadano" max-width="500">
      <v-card class="pa-4">
        <v-card-title>Registrar nuevo ciudadano</v-card-title>
        <v-card-text>
          <v-row dense>
            <v-col cols="6"><v-text-field v-model="nuevoCiu.nombre" label="Nombre" /></v-col>
            <v-col cols="6"><v-text-field v-model="nuevoCiu.apellido" label="Apellido" /></v-col>
          </v-row>
          <v-text-field v-model="nuevoCiu.dni" label="DNI" type="number" />
          <v-text-field v-model="nuevoCiu.email" label="Email" type="email" />
          <v-text-field v-model="nuevoCiu.telefono" label="Teléfono (opcional)" />
          <v-text-field v-model="nuevoCiu.username" label="Nombre de usuario" />
          <v-text-field v-model="nuevoCiu.password" label="Contraseña" type="password" />
          <v-alert v-if="errorCiu" type="error" variant="tonal" density="compact">{{ errorCiu }}</v-alert>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialogNuevoCiudadano = false">Cancelar</v-btn>
          <v-btn color="primary" :loading="loadingCrear" @click="crearCiudadano">Crear</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Diálogo Confirmar Baja -->
    <v-dialog v-model="dialogBaja" max-width="400">
      <v-card class="pa-4">
        <v-card-title>Dar de baja</v-card-title>
        <v-card-text>¿Confirmás la baja de <strong>{{ funcionarioBaja?.nombre }} {{ funcionarioBaja?.apellido }}</strong>?</v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialogBaja = false">Cancelar</v-btn>
          <v-btn color="error" :loading="loadingBaja" @click="darDeBaja">Dar de baja</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Diálogo Asignar tipos a funcionario -->
    <v-dialog v-model="dialogTipos" max-width="500">
      <v-card class="pa-4">
        <v-card-title>Tipos de trámite</v-card-title>
        <v-card-text>
          <p class="text-body-2 mb-3">Tipos que puede resolver <strong>{{ funcionarioTipos?.nombre }} {{ funcionarioTipos?.apellido }}</strong>:</p>
          <v-checkbox v-for="tipo in tiposDisponibles" :key="tipo.id" v-model="tiposSeleccionados" :label="tipo.nombre" :value="tipo.id" density="compact" hide-details />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialogTipos = false">Cancelar</v-btn>
          <v-btn color="primary" :loading="loadingTipos" @click="guardarTipos">Guardar</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Diálogo Nuevo/Editar Tipo (CU16) -->
    <v-dialog v-model="dialogTipoAbm" max-width="450">
      <v-card class="pa-4">
        <v-card-title>{{ tipoEditando ? 'Editar tipo de trámite' : 'Nuevo tipo de trámite' }}</v-card-title>
        <v-card-text>
          <v-text-field v-model="formTipo.nombre" label="Nombre" />
          <v-textarea v-model="formTipo.descripcion" label="Descripción" rows="2" />
          <v-alert v-if="errorTipo" type="error" variant="tonal" density="compact">{{ errorTipo }}</v-alert>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialogTipoAbm = false">Cancelar</v-btn>
          <v-btn color="primary" :loading="loadingTipoAbm" @click="guardarTipo">Guardar</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import api from '../../services/api'

const tabActiva = ref('funcionarios')
const funcionarios = ref([])
const ciudadanos = ref([])
const tiposTramite = ref([])
const loading = ref(false)
const loadingCrear = ref(false)
const loadingBaja = ref(false)

const dialogNuevoFuncionario = ref(false)
const dialogNuevoCiudadano = ref(false)
const dialogBaja = ref(false)
const funcionarioBaja = ref(null)
const errorFunc = ref('')
const errorCiu = ref('')

const nuevoFunc = reactive({ nombre: '', apellido: '', email: '', area: '', fecha_nacimiento: '', username: '', password: '' })
const nuevoCiu = reactive({ nombre: '', apellido: '', dni: '', email: '', telefono: '', username: '', password: '' })

// Asignar tipos a funcionario
const dialogTipos = ref(false)
const funcionarioTipos = ref(null)
const tiposDisponibles = ref([])
const tiposSeleccionados = ref([])
const loadingTipos = ref(false)

// ABM de tipos (CU16)
const dialogTipoAbm = ref(false)
const tipoEditando = ref(null)
const formTipo = reactive({ nombre: '', descripcion: '' })
const errorTipo = ref('')
const loadingTipoAbm = ref(false)

const cargarFuncionarios = async () => {
  loading.value = true
  try { funcionarios.value = (await api.get('/usuarios/funcionarios/')).data }
  catch (err) { console.error(err) } finally { loading.value = false }
}
const cargarCiudadanos = async () => {
  loading.value = true
  try { ciudadanos.value = (await api.get('/usuarios/ciudadanos/')).data }
  catch (err) { console.error(err) } finally { loading.value = false }
}
const cargarTiposTramite = async () => {
  loading.value = true
  try { tiposTramite.value = (await api.get('/tramites/tipos/admin/')).data }
  catch (err) { console.error(err) } finally { loading.value = false }
}

const crearFuncionario = async () => {
  errorFunc.value = ''; loadingCrear.value = true
  try {
    await api.post('/usuarios/registro-funcionario/', { ...nuevoFunc, password2: nuevoFunc.password })
    dialogNuevoFuncionario.value = false
    Object.keys(nuevoFunc).forEach(k => nuevoFunc[k] = '')
    await cargarFuncionarios()
  } catch (err) { errorFunc.value = 'Error al crear el funcionario. Verificá los datos.' }
  finally { loadingCrear.value = false }
}
const crearCiudadano = async () => {
  errorCiu.value = ''; loadingCrear.value = true
  try {
    await api.post('/usuarios/registro-ciudadano/', { ...nuevoCiu, dni: parseInt(nuevoCiu.dni), password2: nuevoCiu.password })
    dialogNuevoCiudadano.value = false
    Object.keys(nuevoCiu).forEach(k => nuevoCiu[k] = '')
    await cargarCiudadanos()
  } catch (err) { errorCiu.value = 'Error al crear el ciudadano. Verificá los datos.' }
  finally { loadingCrear.value = false }
}

const confirmarBaja = (f) => { funcionarioBaja.value = f; dialogBaja.value = true }
const darDeBaja = async () => {
  loadingBaja.value = true
  try { await api.post(`/usuarios/funcionarios/${funcionarioBaja.value.id}/baja/`); dialogBaja.value = false; await cargarFuncionarios() }
  catch (err) { console.error(err) } finally { loadingBaja.value = false }
}
const reactivar = async (f) => {
  try { await api.post(`/usuarios/funcionarios/${f.id}/reactivar/`); await cargarFuncionarios() }
  catch (err) { console.error(err) }
}

const abrirTipos = async (f) => {
  funcionarioTipos.value = f
  tiposSeleccionados.value = f.tipos_tramite?.map(t => t.id) || []
  try { tiposDisponibles.value = (await api.get('/tramites/tipos/')).data } catch (err) { console.error(err) }
  dialogTipos.value = true
}
const guardarTipos = async () => {
  loadingTipos.value = true
  try { await api.post(`/usuarios/funcionarios/${funcionarioTipos.value.id}/tipos/`, { tipos: tiposSeleccionados.value }); dialogTipos.value = false; await cargarFuncionarios() }
  catch (err) { console.error(err) } finally { loadingTipos.value = false }
}

const abrirNuevoTipo = () => {
  tipoEditando.value = null
  formTipo.nombre = ''; formTipo.descripcion = ''; errorTipo.value = ''
  dialogTipoAbm.value = true
}
const abrirEditarTipo = (t) => {
  tipoEditando.value = t.id
  formTipo.nombre = t.nombre; formTipo.descripcion = t.descripcion || ''; errorTipo.value = ''
  dialogTipoAbm.value = true
}
const guardarTipo = async () => {
  errorTipo.value = ''
  if (!formTipo.nombre.trim()) { errorTipo.value = 'El nombre es obligatorio.'; return }
  loadingTipoAbm.value = true
  try {
    if (tipoEditando.value) {
      await api.put(`/tramites/tipos/admin/${tipoEditando.value}/`, { nombre: formTipo.nombre, descripcion: formTipo.descripcion })
    } else {
      await api.post('/tramites/tipos/admin/', { nombre: formTipo.nombre, descripcion: formTipo.descripcion })
    }
    dialogTipoAbm.value = false
    await cargarTiposTramite()
  } catch (err) { errorTipo.value = err.response?.data?.error || 'Error al guardar el tipo.' }
  finally { loadingTipoAbm.value = false }
}
const toggleTipo = async (t) => {
  try { await api.post(`/tramites/tipos/admin/${t.id}/toggle/`); await cargarTiposTramite() }
  catch (err) { console.error(err) }
}

watch(tabActiva, (val) => {
  if (val === 'funcionarios') cargarFuncionarios()
  else if (val === 'ciudadanos') cargarCiudadanos()
  else cargarTiposTramite()
})

onMounted(cargarFuncionarios)
</script>