import java.util.List;

public class PayrollExport {
    public String export(List<Worker> list, String month, int year, String currency) {
        StringBuilder sb = new StringBuilder();
        for (Worker w : list) {
            if (w != null) {
                if (w.isActive()) {
                    double pay = w.getHours() * w.getRate();
                    if (w.getHours() > 160) {
                        pay = pay + (w.getHours() - 160) * w.getRate() * 0.5;
                    }
                    double tax = pay * 0.18 + pay * 0.05;
                    sb.append(w.getFirstName() + " " + w.getLastName() + ";"
                        + (pay - tax) + " " + currency + ";" + month + "." + year + "\n");
                }
            }
        }
        return sb.toString();
    }
}
