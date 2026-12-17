from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Avg, Count, F, ExpressionWrapper, DurationField

from .models import Tramite, TipoTramite, Estado, Comentario, Resolucion, Adjunto
from apps.usuarios.models import Funcionario
from .serializers import (
    TramiteCrearSerializer,
    TramiteListSerializer,
    TramiteDetalleSerializer,
    TipoTramiteSerializer,
    CambiarEstadoSerializer,
    AsignarTramiteSerializer,
    DevolucionSerializer,
    ComentarioCrearSerializer,
    ComentarioSerializer,
    ResolucionCrearSerializer,
    ResolucionSerializer,
    ReclamoSerializer,
    ReplicaSerializer,
    AdjuntoSerializer,
)


class TipoTramiteListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tipos = TipoTramite.objects.filter(activo=True)
        serializer = TipoTramiteSerializer(tipos, many=True)
        return Response(serializer.data)


class TramiteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.rol == 'ciudadano':
            tramites = Tramite.objects.filter(ciudadano=user.ciudadano)
        elif user.rol == 'funcionario':
            # El funcionario solo ve trámites de sus tipos asignados
            tipos_ids = user.funcionario.tipos_tramite.values_list(
                'id', flat=True)
            asignados_only = request.query_params.get('asignados', None)
            if asignados_only:
                tramites = Tramite.objects.filter(
                    funcionario_asignado=user.funcionario,
                    tipo_id__in=tipos_ids
                )
            else:
                tramites = Tramite.objects.filter(tipo_id__in=tipos_ids)
        else:
            # Administrador ve todos
            tramites = Tramite.objects.all()

        fecha_desde = request.query_params.get('fecha_desde', None)
        fecha_hasta = request.query_params.get('fecha_hasta', None)
        if fecha_desde:
            tramites = tramites.filter(fecha_inicio__gte=fecha_desde)
        if fecha_hasta:
            tramites = tramites.filter(fecha_inicio__lte=fecha_hasta)

        estado = request.query_params.get('estado', None)
        if estado:
            tramites = tramites.filter(estado_actual=estado)

        serializer = TramiteListSerializer(tramites, many=True)
        return Response(serializer.data)

    def post(self, request):
        if request.user.rol != 'ciudadano':
            return Response(
                {'error': 'Solo los ciudadanos pueden registrar trámites.'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = TramiteCrearSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            tramite = serializer.save()
            return Response(
                TramiteDetalleSerializer(tramite).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TramiteDetalleView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user
        tramite = get_object_or_404(Tramite, pk=pk)

        if user.rol == 'ciudadano' and tramite.ciudadano != user.ciudadano:
            return Response(
                {'error': 'No tenés permiso para ver este trámite.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = TramiteDetalleSerializer(tramite)
        return Response(serializer.data)


class CambiarEstadoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'funcionario':
            return Response(
                {'error': 'Solo los funcionarios pueden cambiar el estado.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)
        serializer = CambiarEstadoSerializer(data=request.data)

        if serializer.is_valid():
            nuevo_estado = serializer.validated_data['tipo_estado']
            motivo = serializer.validated_data.get('motivo', '')

            Estado.objects.create(
                tramite=tramite,
                funcionario=request.user.funcionario,
                tipo_estado=nuevo_estado,
                motivo=motivo,
            )

            tramite.estado_actual = nuevo_estado
            if nuevo_estado == 'finalizado':
                tramite.fecha_fin = timezone.now().date()
            tramite.save()

            return Response(TramiteDetalleSerializer(tramite).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AsignarTramiteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'funcionario':
            return Response(
                {'error': 'Solo los funcionarios pueden asignar trámites.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)
        serializer = AsignarTramiteSerializer(data=request.data)

        if serializer.is_valid():
            funcionario_id = serializer.validated_data['funcionario_id']
            funcionario = Funcionario.objects.get(pk=funcionario_id)

            tramite.funcionario_asignado = funcionario
            if tramite.estado_actual == 'pendiente':
                tramite.estado_actual = 'en_proceso'
                Estado.objects.create(
                    tramite=tramite,
                    funcionario=request.user.funcionario,
                    tipo_estado='en_proceso',
                    motivo=f'Trámite asignado a {funcionario.nombre} {funcionario.apellido}',
                )
            tramite.save()

            return Response(TramiteDetalleSerializer(tramite).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DevolucionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'funcionario':
            return Response(
                {'error': 'Solo los funcionarios pueden devolver trámites.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)
        serializer = DevolucionSerializer(data=request.data)

        if serializer.is_valid():
            motivo = serializer.validated_data['motivo']

            Estado.objects.create(
                tramite=tramite,
                funcionario=request.user.funcionario,
                tipo_estado='devuelto',
                motivo=motivo,
            )

            tramite.estado_actual = 'devuelto'
            tramite.save()

            Comentario.objects.create(
                tramite=tramite,
                funcionario=request.user.funcionario,
                texto=f'[DEVOLUCIÓN] {motivo}',
            )

            return Response(TramiteDetalleSerializer(tramite).data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ComentarioView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        tramite = get_object_or_404(Tramite, pk=pk)
        comentarios = tramite.comentarios.all()
        serializer = ComentarioSerializer(comentarios, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        tramite = get_object_or_404(Tramite, pk=pk)
        serializer = ComentarioCrearSerializer(data=request.data)

        if serializer.is_valid():
            texto = serializer.validated_data['texto']
            user = request.user

            comentario = Comentario.objects.create(
                tramite=tramite,
                funcionario=user.funcionario if user.rol == 'funcionario' else None,
                ciudadano=user.ciudadano if user.rol == 'ciudadano' else None,
                texto=texto,
            )

            return Response(
                ComentarioSerializer(comentario).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ─── Día 6: CU11 — Generar respuesta/resolución a un trámite ────────────────

class ResolucionView(APIView):
    """
    GET  /api/tramites/<id>/resoluciones/    → lista resoluciones del trámite
    POST /api/tramites/<id>/resoluciones/    → CU11 — crear resolución
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        tramite = get_object_or_404(Tramite, pk=pk)
        resoluciones = tramite.resoluciones.all()
        serializer = ResolucionSerializer(resoluciones, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        if request.user.rol != 'funcionario':
            return Response(
                {'error': 'Solo los funcionarios pueden emitir resoluciones.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)
        serializer = ResolucionCrearSerializer(data=request.data)

        if serializer.is_valid():
            descripcion = serializer.validated_data['descripcion']
            finalizar = serializer.validated_data['finalizar']

            # Crear la resolución
            resolucion = Resolucion.objects.create(
                tramite=tramite,
                funcionario=request.user.funcionario,
                descripcion=descripcion,
            )

            # Si el funcionario elige finalizar el trámite junto con la resolución
            if finalizar:
                Estado.objects.create(
                    tramite=tramite,
                    funcionario=request.user.funcionario,
                    tipo_estado='finalizado',
                    motivo=f'Trámite finalizado con resolución #{resolucion.pk}',
                )
                tramite.estado_actual = 'finalizado'
                tramite.fecha_fin = timezone.now().date()
                tramite.save()

            return Response(
                TramiteDetalleSerializer(tramite).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ReclamoView(APIView):
    """
    POST /api/tramites/<id>/reclamo/ → CU04
    Solo ciudadanos, solo si el trámite está vencido.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'ciudadano':
            return Response(
                {'error': 'Solo los ciudadanos pueden presentar reclamos.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)

        # El ciudadano solo puede reclamar sus propios trámites
        if tramite.ciudadano != request.user.ciudadano:
            return Response(
                {'error': 'No podés reclamar sobre este trámite.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Verificar que esté vencido
        hoy = timezone.now().date()
        if not tramite.vencimiento or tramite.vencimiento >= hoy:
            return Response(
                {'error': 'El trámite aún no está vencido.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if tramite.estado_actual == 'finalizado':
            return Response(
                {'error': 'No se puede reclamar sobre un trámite finalizado.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReclamoSerializer(data=request.data)
        if serializer.is_valid():
            motivo = serializer.validated_data['motivo']

            Comentario.objects.create(
                tramite=tramite,
                ciudadano=request.user.ciudadano,
                texto=f'[RECLAMO] {motivo}',
            )

            return Response(
                TramiteDetalleSerializer(tramite).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ReplicaView(APIView):
    """
    POST /api/tramites/<id>/replica/ → CU12
    Solo ciudadanos, solo si el trámite está finalizado.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'ciudadano':
            return Response(
                {'error': 'Solo los ciudadanos pueden presentar réplicas.'},
                status=status.HTTP_403_FORBIDDEN
            )

        tramite = get_object_or_404(Tramite, pk=pk)

        if tramite.ciudadano != request.user.ciudadano:
            return Response(
                {'error': 'No podés replicar sobre este trámite.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if tramite.estado_actual != 'finalizado':
            return Response(
                {'error': 'Solo se pueden replicar trámites finalizados.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReplicaSerializer(data=request.data)
        if serializer.is_valid():
            motivo = serializer.validated_data['motivo']

            Comentario.objects.create(
                tramite=tramite,
                ciudadano=request.user.ciudadano,
                texto=f'[RÉPLICA] {motivo}',
            )

            return Response(
                TramiteDetalleSerializer(tramite).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class EstadisticasView(APIView):
    """
    GET /api/tramites/estadisticas/
    Devuelve métricas de tiempo de resolución para el panel del funcionario.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.rol != 'funcionario':
            return Response(
                {'error': 'Solo los funcionarios pueden ver estadísticas.'},
                status=status.HTTP_403_FORBIDDEN
            )

        finalizados = Tramite.objects.filter(
            estado_actual='finalizado',
            fecha_fin__isnull=False,
        )

        # Total resueltos
        total_resueltos = finalizados.count()

        # Promedio general de días de resolución
        promedio_dias = 0
        if total_resueltos > 0:
            duraciones = [
                (t.fecha_fin - t.fecha_inicio).days
                for t in finalizados
            ]
            promedio_dias = round(sum(duraciones) / len(duraciones), 1)

        # Promedio por tipo de trámite
        por_tipo = []
        tipos = TipoTramite.objects.filter(activo=True)
        for tipo in tipos:
            tramites_tipo = finalizados.filter(tipo=tipo)
            cantidad = tramites_tipo.count()
            if cantidad > 0:
                dias = [
                    (t.fecha_fin - t.fecha_inicio).days
                    for t in tramites_tipo
                ]
                por_tipo.append({
                    'tipo': tipo.nombre,
                    'cantidad': cantidad,
                    'promedio_dias': round(sum(dias) / len(dias), 1),
                })

        # Trámites activos (pendientes + en proceso)
        activos = Tramite.objects.exclude(
            estado_actual__in=['finalizado', 'cancelado']
        ).count()

        return Response({
            'total_resueltos': total_resueltos,
            'promedio_dias_resolucion': promedio_dias,
            'tramites_activos': activos,
            'por_tipo': por_tipo,
        })


class AdjuntoView(APIView):
    """
    GET  /api/tramites/<id>/adjuntos/     → lista adjuntos del trámite
    POST /api/tramites/<id>/adjuntos/     → subir nuevo adjunto (multipart/form-data)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        tramite = get_object_or_404(Tramite, pk=pk)
        adjuntos = tramite.adjuntos.all()
        serializer = AdjuntoSerializer(adjuntos, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        tramite = get_object_or_404(Tramite, pk=pk)

        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'error': 'No se recibió ningún archivo.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validar tipo de archivo
        extensiones_validas = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx']
        extension = archivo.name.split('.')[-1].lower()
        if extension not in extensiones_validas:
            return Response(
                {'error': f'Tipo de archivo no permitido. Se aceptan: {", ".join(extensiones_validas)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validar tamaño (5MB)
        if archivo.size > 5 * 1024 * 1024:
            return Response(
                {'error': 'El archivo supera el tamaño máximo de 5MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        adjunto = Adjunto.objects.create(
            tramite=tramite,
            archivo=archivo,
            nombre_archivo=archivo.name,
        )

        return Response(
            AdjuntoSerializer(adjunto).data,
            status=status.HTTP_201_CREATED
        )


class TipoTramiteAdminView(APIView):
    """
    CU16 - Gestionar tipos y categorías de trámite.
    GET  /api/tramites/tipos/admin/   -> lista todos (incluye inactivos)
    POST /api/tramites/tipos/admin/   -> crear tipo
    Solo administrador.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.rol != 'administrador':
            return Response({'error': 'Solo el administrador puede gestionar tipos.'},
                            status=status.HTTP_403_FORBIDDEN)
        tipos = TipoTramite.objects.all().order_by('nombre')
        data = [{'id': t.id, 'nombre': t.nombre,
                 'descripcion': t.descripcion, 'activo': t.activo} for t in tipos]
        return Response(data)

    def post(self, request):
        if request.user.rol != 'administrador':
            return Response({'error': 'Solo el administrador puede crear tipos.'},
                            status=status.HTTP_403_FORBIDDEN)
        nombre = (request.data.get('nombre') or '').strip()
        descripcion = (request.data.get('descripcion') or '').strip()
        if not nombre:
            return Response({'error': 'El nombre es obligatorio.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if TipoTramite.objects.filter(nombre__iexact=nombre).exists():
            return Response({'error': 'Ya existe un tipo con ese nombre.'},
                            status=status.HTTP_400_BAD_REQUEST)
        tipo = TipoTramite.objects.create(
            nombre=nombre, descripcion=descripcion)
        return Response({'id': tipo.id, 'nombre': tipo.nombre,
                         'descripcion': tipo.descripcion, 'activo': tipo.activo},
                        status=status.HTTP_201_CREATED)


class TipoTramiteEditarView(APIView):
    """
    PUT /api/tramites/tipos/admin/<id>/ -> editar nombre/descripción. Solo admin.
    """
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        if request.user.rol != 'administrador':
            return Response({'error': 'Solo el administrador puede editar tipos.'},
                            status=status.HTTP_403_FORBIDDEN)
        tipo = get_object_or_404(TipoTramite, pk=pk)
        nombre = (request.data.get('nombre') or tipo.nombre).strip()
        descripcion = request.data.get('descripcion', tipo.descripcion)
        if not nombre:
            return Response({'error': 'El nombre es obligatorio.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if TipoTramite.objects.filter(nombre__iexact=nombre).exclude(pk=pk).exists():
            return Response({'error': 'Ya existe otro tipo con ese nombre.'},
                            status=status.HTTP_400_BAD_REQUEST)
        tipo.nombre = nombre
        tipo.descripcion = descripcion
        tipo.save()
        return Response({'id': tipo.id, 'nombre': tipo.nombre,
                         'descripcion': tipo.descripcion, 'activo': tipo.activo})


class TipoTramiteToggleView(APIView):
    """
    POST /api/tramites/tipos/admin/<id>/toggle/ -> activar/desactivar. Solo admin.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.rol != 'administrador':
            return Response({'error': 'Solo el administrador puede cambiar el estado.'},
                            status=status.HTTP_403_FORBIDDEN)
        tipo = get_object_or_404(TipoTramite, pk=pk)
        tipo.activo = not tipo.activo
        tipo.save()
        return Response({'id': tipo.id, 'activo': tipo.activo})
