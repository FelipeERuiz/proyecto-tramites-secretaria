<template>
  <div>
    <v-btn variant="text" prepend-icon="mdi-arrow-left" @click="volverDashboard" class="mb-4">
      Volver a mis trámites
    </v-btn>

    <v-card class="pa-6" max-width="600">
      <v-card-title class="text-h6 pb-4">
        <v-icon start icon="mdi-file-plus" />
        Nuevo Trámite
      </v-card-title>

      <v-card-text>
        <v-select
          v-model="form.tipo_id"
          :items="tipos"
          item-title="nombre"
          item-value="id"
          label="Tipo de trámite"
          prepend-inner-icon="mdi-folder-open"
          :error-messages="errors.tipo_id"
          :loading="loadingTipos"
        />

        <v-textarea
          v-model="form.descripcion"
          label="Descripción del trámite"
          prepend-inner-icon="mdi-text"
          :error-messages="errors.descripcion"
          rows="4"
          class="mt-2"
          placeholder="Describí el motivo de tu solicitud..."
        />

        <v-text-field
          v-model="form.vencimiento"
          label="Fecha de vencimiento (opcional)"
          type="date"
          prepend-inner-icon="mdi-calendar"
          class="mt-2"
        />

        <v-text-field
          v-model="form.fecha_estimada_resolucion"
          label="Fecha estimada de resolución (opcional)"
          type="date"
          prepend-inner-icon="mdi-calendar-clock"
          class="mt-2"
          hint="Indicá cuándo esperás que se resuelva el trámite"
          persistent-hint
        />

        <v-file-input
          v-model="archivos"
          label="Adjuntar documentación (opcional)"
          prepend-inner-icon="mdi-paperclip"
          accept=".pdf,.jpg,.jpeg,.png,.doc,.docx"
          multiple
          chips
          show-size
          class="mt-4"
          hint="PDF, imágenes o Word. Máx 5MB por archivo."
          persistent-hint
        />

        <v-alert
          v-if="exito"
          type="success"
          variant="tonal"
          class="mt-4"
          density="compact"
        >
          ¡Trámite registrado exitosamente! Redirigiendo...
        </v-alert>

        <v-alert
          v-if="errorGeneral"
          type="error"
          variant="tonal"
          class="mt-4"
          density="compact"
        >
          {{ errorGeneral }}
        </v-alert>
      </v-card-text>

      <v-card-actions class="px-4 pb-4">
        <v-spacer />
        <v-btn variant="text" @click="volverDashboard">Cancelar</v-btn>
        <v-btn
          color="primary"
          :loading="loading"
          :disabled="exito"
          @click="registrarTramite"
          prepend-icon="mdi-send"
        >
          Registrar trámite
        </v-btn>
      </v-card-actions>
    </v-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../services/api'

const router = useRouter()

const tipos        = ref([])
const loadingTipos = ref(false)
const loading      = ref(false)
const exito        = ref(false)
const errorGeneral = ref('')
const errors       = reactive({ tipo_id: '', descripcion: '' })

const form = reactive({
  tipo_id:     null,
  descripcion: '',
  vencimiento: '',
  fecha_estimada_resolucion: '',
})

const archivos = ref([])
const volverDashboard = () => {
  window.location.href = '/dashboard'
}

const cargarTipos = async () => {
  loadingTipos.value = true
  try {
    const { data } = await api.get('/tramites/tipos/')
    tipos.value = data
  } catch {
    errorGeneral.value = 'No se pudieron cargar los tipos de trámite.'
  } finally {
    loadingTipos.value = false
  }
}

const registrarTramite = async () => {
  errors.tipo_id = ''
  errors.descripcion = ''
  errorGeneral.value = ''

  if (!form.tipo_id)     { errors.tipo_id = 'Seleccioná un tipo de trámite'; return }
  if (!form.descripcion) { errors.descripcion = 'La descripción es obligatoria'; return }

  loading.value = true
  try {
    // 1. Crear el trámite
    const payload = {
      tipo_id:     form.tipo_id,
      descripcion: form.descripcion,
    }
    if (form.vencimiento) payload.vencimiento = form.vencimiento
    if (form.fecha_estimada_resolucion) {
      payload.fecha_estimada_resolucion = form.fecha_estimada_resolucion
    }

    const { data: tramite } = await api.post('/tramites/', payload)

    // 2. Subir adjuntos si hay
    if (archivos.value && archivos.value.length > 0) {
      const archivosArr = Array.isArray(archivos.value) ? archivos.value : [archivos.value]
      for (const archivo of archivosArr) {
        const formData = new FormData()
        formData.append('archivo', archivo)
        try {
          await api.post(`/tramites/${tramite.id}/adjuntos/`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
          })
        } catch (e) {
          console.error(`Error al subir ${archivo.name}:`, e)
        }
      }
    }

    if (typeof notify === 'function') notify('Trámite registrado exitosamente')
    router.push({ name: 'Dashboard' })
  } catch (err) {
    errorGeneral.value = err.response?.data?.error || 'Error al registrar el trámite.'
  } finally {
    loading.value = false
  }
}

onMounted(cargarTipos)
</script>