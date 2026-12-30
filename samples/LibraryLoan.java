import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

public class LibraryLoan {
    private Reader reader;
    private LocalDate due;

    public double fine(LocalDate today) {
        long days = ChronoUnit.DAYS.between(due, today);
        if (days <= 0) return 0;
        double rate = 2.0;
        if (reader.getAge() < 18) rate = 1.0;
        if (reader.getCategory().equals("teacher")) rate = 0.5;
        if (reader.getDebt() > 100) rate = rate * 2;
        return days * rate;
    }

    public String card() {
        return reader.getName() + ", " + reader.getStreet() + ", "
            + reader.getCity() + ", " + reader.getZip();
    }
}
