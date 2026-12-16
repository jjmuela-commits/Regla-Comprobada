import java.util.List;

public class Usuarios {

    private final List<Usuario> lista;

    public Usuarios(List<Usuario> lista) {
        this.lista = lista;
    }

    public Usuario buscar(String correo) {
        for (Usuario u : lista) {
            if (u.getCorreo().equals(correo)) {
                return u;
            }
        }
        return null;
    }

    public String rol(Usuario u) {
        if (u.esAdmin()) {
            return "admin";
        } else if (u.esDocente()) {
            return "docente";
        }
        return "estudiante";
    }

    public int activos() {
        int total = 0;
        for (Usuario u : lista) {
            if (u.estaActivo() && !u.estaBloqueado()) {
                total++;
            }
        }
        return total;
    }
}
