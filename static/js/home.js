$(document).ready(function () {

    // === Crear spinner de carga ===
    const spinner = $('<div id="spinner" class="text-center" style="display:none; position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(255,255,255,0.7); z-index:9999;">' +
                      '<div class="spinner-border text-primary" role="status" style="position:absolute; top:50%; left:50%; transform:translate(-50%, -50%); width:4rem; height:4rem;">' +
                      '<span class="visually-hidden">Cargando...</span></div><br>' +
                      '<p style="position:absolute; top:58%; left:50%; transform:translateX(-50%); font-weight:500; color:#0061a8;">Cargando datos...</p></div>');
    $('body').append(spinner);

    function mostrarSpinner() { $('#spinner').fadeIn(150); }
    function ocultarSpinner() { $('#spinner').fadeOut(200); }

    // === Inicialización del DataTable ===
    const tabla = $('#tablaDatos').DataTable({
        scrollX: true, // Para que funcione el scroll horizontal sin mover botones
        responsive: false,
        dom: '<"top d-flex justify-content-between align-items-center flex-wrap"lfB>rt<"bottom d-flex justify-content-between align-items-center flex-wrap"ip>',
        buttons: [
            { extend: 'excelHtml5', text: '📊 Excel', className: 'btn btn-success btn-sm' },
            { extend: 'pdfHtml5', text: '📄 PDF', className: 'btn btn-danger btn-sm' },
            { extend: 'print', text: '🖨️ Imprimir', className: 'btn btn-secondary btn-sm' }
        ],
        language: {
            url: "//cdn.datatables.net/plug-ins/1.13.5/i18n/es-ES.json"
        },
        lengthMenu: [[10, 50, 100, -1], [10, 50, 100, "Todos"]],
        pageLength: 10,
        order: []
    });

    // === Botón "Filtrar" (por ID y/o Fecha_SOLO) ===
    $('#btnFiltrar').on('click', function () {
        const id = $('#filtroId').val().trim();
        const fecha = $('#filtroFecha').val();

        mostrarSpinner();
        $.getJSON('/filtrar', { id: id, fecha: fecha }, function (data) {
            tabla.clear();
            data.forEach(fila => {
                const valores = Object.values(fila);
                tabla.row.add(valores);
            });
            tabla.draw();
        }).fail(function () {
            alert('❌ Error al filtrar los datos.');
        }).always(function () {
            ocultarSpinner();
        });
    });

    // === Botón "Mostrar solo hoy" ===
    $('#btnHoy').on('click', function () {
        mostrarSpinner();
        $.getJSON('/filtrar_hoy', function (data) {
            tabla.clear();
            data.forEach(fila => {
                const valores = Object.values(fila);
                tabla.row.add(valores);
            });
            tabla.draw();
        }).fail(function () {
            alert('❌ Error al cargar los registros de hoy.');
        }).always(function () {
            ocultarSpinner();
        });
    });

    // === Botón "Mostrar Todo" ===
    $('#btnReset').on('click', function () {
        $('#filtroId').val('');
        $('#filtroFecha').val('');
        mostrarSpinner();
        setTimeout(() => {
            location.reload(); // recarga toda la tabla original
        }, 300);
    });

    // === Visual mejora: tooltips para botones ===
    $('.dt-button').attr('title', 'Exportar o imprimir');

});
