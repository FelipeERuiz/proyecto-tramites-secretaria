<template>
  <v-container class="fill-height" fluid>
    <v-row justify="center" align="center">
      <v-col cols="12" sm="8" md="4">
        <div class="text-center mb-6">
          <v-icon icon="mdi-lock-question" size="64" color="primary" />
          <h1 class="text-h5 mt-2">Recuperar acceso</h1>
          <p class="text-body-2 text-grey">
            Ingresá tu email para recuperar tu cuenta
          </p>
        </div>

        <v-card class="pa-6">
          <v-card-text>
            <v-text-field
              v-model="email"
              label="Correo electrónico"
              type="email"
              prepend-inner-icon="mdi-email"
              :error-messages="error"
              @keyup.enter="buscar"
            />

            <v-alert v-if="exito" type="success" variant="tonal" density="compact" class="mt-2">
              {{ mensaje }}
            </v-alert>

            <v-btn
              color="primary"
              size="large"
              block
              class="mt-4"
              :loading="loading"
              :disabled="exito"
              @click="buscar"
            >
              Buscar
            </v-btn>
          </v-card-text>

          <v-card-actions class="justify-center">
            <v-btn variant="text" size="small" color="primary" @click="$router.push({ name: 'Login' })">
              Volver al inicio de sesión
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup>
import { ref } from 'vue'
import api from '../services/api'

const email = ref('')
const loading = ref(false)
const error = ref('')
const exito = ref(false)
const mensaje = ref('')

const buscar = async () => {
  error.value = ''
  if (!email.value) {
    error.value = 'Ingresá un email.'
    return
  }
  loading.value = true
  try {
    const { data } = await api.post('/usuarios/recuperar-sesion/', {
      email: email.value,
    })
    exito.value = true
    mensaje.value = data.mensaje
  } catch (err) {
    error.value = err.response?.data?.error || 'Error al procesar la solicitud.'
  } finally {
    loading.value = false
  }
}
</script>