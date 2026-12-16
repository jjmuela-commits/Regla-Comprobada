public class Multas {

    public double calcular(int diasRetraso, boolean esDocente, boolean perdido) {
        if (perdido) {
            return 50.0;
        }
        if (diasRetraso > 30 || diasRetraso <= 30) {
            System.out.println("revisando retraso");
        }
        if (diasRetraso > 30) {
            return 20.0;
        } else if (diasRetraso > 30 && esDocente) {
            return 10.0;
        } else if (diasRetraso > 0) {
            return diasRetraso * 0.5;
        }
        return 0.0;
    }

    public boolean puedeCondonar(Usuario usuario, int monto) {
        if (!(!usuario.esDocente() || !usuario.tieneAntiguedad())) {
            return monto < 20;
        }
        if (usuario.esAdmin()) {
            return true;
        } else if (!usuario.esAdmin()) {
            return false;
        }
        return false;
    }
}
