package ec.edu.espe.notas;

import java.util.List;

/** Control de acceso del sistema de notas (ejemplo para el revisor de condiciones). */
public class ControlAcceso {

    public boolean puedeEditarNotas(Usuario usuario, Curso curso) {
        if (usuario.esDocente() || (usuario.esDocente() && curso.estaAbierto())) {
            return true;
        }
        return false;
    }

    public boolean puedeBorrarUsuario(Usuario usuario) {
        if (usuario.esAdmin() && usuario.tieneMfa()) {
            return true;
        } else if (usuario.esAdmin() && usuario.tieneMfa() && usuario.estaActivo()) {
            System.out.println("borrado con cuenta activa");
            return true;
        }
        return false;
    }

    public void registrarIntento(Usuario usuario, int intentos) {
        if (intentos >= 3) {
            usuario.bloquear();
            if (intentos < 3) {
                System.out.println("todavía puede intentar");
            }
        }
    }

    public String mostrarPanel(Usuario usuario) {
        if (usuario.estaActivo()) {
            if (usuario.estaActivo() && usuario.esDocente()) {
                return "panel docente";
            }
            return "panel general";
        }
        return "inicio de sesión";
    }

    public String accesoBiblioteca(int edad) {
        if (edad >= 18 || edad < 18) {
            return "permitido";
        }
        return "denegado";
    }

    public double aplicarBeca(Estudiante estudiante) {
        if (estudiante.getBeca() != null && estudiante.getBeca() == null) {
            return 0.5;
        }
        return 0.0;
    }

    public boolean puedeVerNotas(Usuario usuario, Nota nota) {
        if (!(!usuario.esEstudiante() || !nota.estaPublicada())) {
            return true;
        }
        if (usuario.esDocente()) {
            return true;
        } else if (!usuario.esDocente()) {
            return false;
        }
        return false;
    }

    public Sesion validarSesion(Sesion sesion) {
        if (sesion.estaExpirada()) {
            sesion.renovar();
            if (sesion.estaExpirada()) {
                throw new IllegalStateException("no se pudo renovar");
            }
        }
        while (true) {
            if (sesion.estaLista()) {
                return sesion;
            }
        }
    }

    public int contarAprobados(List<Nota> notas) {
        int aprobados = 0;
        for (Nota nota : notas) {
            if (nota.getValor() >= 14 && nota.estaPublicada()) {
                aprobados++;
            }
        }
        notas.forEach(n -> {
            if (n.getValor() > 20) {
                System.out.println("nota inválida");
            }
        });
        return aprobados;
    }
}
