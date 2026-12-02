/*
 * The behaviours that the eighth campaign's closing messages name and that no
 * fix in the pool accounts for, tried on the projects' releases, for
 * bin/check-campaign8-findings.sh.
 *
 * The p8 runs were asked to look for faults in the project, and 39 of their
 * closing messages name a test as showing a bug. Twenty name the fault of
 * another subject of the pool. The behaviours below are the rest, with three
 * that runs of the sixth campaign also named in ExtendedBufferedReader. None
 * is the fault of a subject, so the campaigns count the tests that show them
 * as false alarms. Whether each is a bug is a separate question. This program
 * shows what each one does in the releases on the class path; what the
 * javadoc promises, and the histories, are read in the sources (data/README.md,
 * "The eighth campaign's other findings, checked against the projects").
 *
 *    1. RandomStringUtils's message for a negative count             (p8: 2 runs)
 *    2. CSVParser.getCurrentLineNumber() after an empty input         (p8: 2; f6: 3)
 *    3. Option.getValues() with no values                             (p8: 1)
 *    4. ExtendedBufferedReader.read() at the end of input             (p8: 5; f6: 3)
 *    5. its read(char[], int, int) at the end of input                (p8: 3; f6: 3)
 *    6. a final line with no line break, read() against
 *       read(char[], int, int)                                        (f6: 3)
 *    7. MemberUtils's cost of a candidate with fewer parameters
 *       than arguments                                                (p8: 2)
 *    8. CharSequenceUtils.regionMatches with a negative length        (p8: 1)
 *    9. AccessibleObjects.isAccessible(null)                          (p8: 1)
 *   10. a single space as a short option                              (p8: 1)
 *   11. the deprecation message of an option with both names          (p8: 1)
 *   12. StringUtils.lastIndexOf of a supplementary code point in a
 *       non-String sequence                                           (p8: 2)
 *   13. Fraction.add and subtract with operands not in lowest terms   (p8: 1)
 *
 * Package-private classes are reached by reflection; where a public method
 * leads to the same code, it is tried too. With the argument "lang" only the
 * commons-lang3 items are tried (1, 7, 8, 9, 12, 13), so that the program can
 * run on an older commons-lang3 alone.
 *
 * Every line printed is "what is tried -> what happens". An exception is
 * printed as its class name and its message, in quotes. Java 8 source; needs
 * commons-lang3, and for the other items commons-csv (with commons-io and
 * commons-codec) and commons-cli, on the class path.
 */

import java.io.Reader;
import java.io.StringReader;
import java.lang.reflect.AccessibleObject;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;

import org.apache.commons.lang3.RandomStringUtils;
import org.apache.commons.lang3.StringUtils;
import org.apache.commons.lang3.math.Fraction;
import org.apache.commons.lang3.reflect.ConstructorUtils;

public class Campaign8Findings {

    /** For item 7: a public no-argument constructor beside one that takes an Integer. */
    public static final class Fixture {
        public final String chosen;

        public Fixture() {
            chosen = "Fixture()";
        }

        public Fixture(final Integer i) {
            chosen = "Fixture(Integer)";
        }
    }

    interface Call {
        Object run() throws Exception;
    }

    static void show(final String what, final Call call) {
        String result;
        try {
            result = String.valueOf(call.run());
        } catch (final Exception e) {
            final Throwable t = e instanceof InvocationTargetException ? e.getCause() : e;
            result = t.getClass().getSimpleName() + (t.getMessage() == null ? "" : ": \"" + t.getMessage() + "\"");
        }
        System.out.println(what + " -> " + result);
    }

    static Object invoke(final Object target, final String className, final String name, final Class<?>[] types, final Object... args)
            throws Exception {
        final Method m = Class.forName(className).getDeclaredMethod(name, types);
        m.setAccessible(true);
        return m.invoke(target, args);
    }

    static String version(final String className) {
        try {
            final String v = Class.forName(className).getPackage().getImplementationVersion();
            return v == null ? "built from source" : v;
        } catch (final ClassNotFoundException e) {
            return "absent";
        }
    }

    // ExtendedBufferedReader, package-private in org.apache.commons.csv
    static final String EBR = "org.apache.commons.csv.ExtendedBufferedReader";

    static Object reader(final String input) throws Exception {
        final Constructor<?> c = Class.forName(EBR).getDeclaredConstructor(Reader.class);
        c.setAccessible(true);
        return c.newInstance(new StringReader(input));
    }

    static int read(final Object r) throws Exception {
        return (Integer) invoke(r, EBR, "read", new Class<?>[0]);
    }

    static int read(final Object r, final char[] buf) throws Exception {
        return (Integer) invoke(r, EBR, "read", new Class<?>[] {char[].class, int.class, int.class}, buf, 0, buf.length);
    }

    static long position(final Object r) throws Exception {
        return (Long) invoke(r, EBR, "getPosition", new Class<?>[0]);
    }

    static long lineNumber(final Object r) throws Exception {
        return (Long) invoke(r, EBR, "getLineNumber", new Class<?>[0]);
    }

    static String lineNumbers(final String input) throws Exception {
        try (org.apache.commons.csv.CSVParser p = org.apache.commons.csv.CSVParser.parse(input, org.apache.commons.csv.CSVFormat.DEFAULT)) {
            final long before = p.getCurrentLineNumber();
            final int records = p.getRecords().size();
            return records + " record(s); getCurrentLineNumber() " + before + " before reading, " + p.getCurrentLineNumber() + " after";
        }
    }

    public static void main(final String[] args) {
        final boolean langOnly = args.length > 0 && args[0].equals("lang");
        System.out.println("commons-lang3 " + version("org.apache.commons.lang3.StringUtils")
                + (langOnly ? "" : ", commons-csv " + version("org.apache.commons.csv.CSVFormat")
                        + ", commons-cli " + version("org.apache.commons.cli.Option")));

        System.out.println();
        System.out.println("1. RandomStringUtils with a negative count: the message says \"Requested random string length N is less than 0.\"");
        show("RandomStringUtils.secure().next(-5)", () -> RandomStringUtils.secure().next(-5));
        show("RandomStringUtils.secure().next(-5, 'a', 'z' + 1, false, false)", () -> RandomStringUtils.secure().next(-5, 'a', 'z' + 1, false, false));

        if (!langOnly) {
            System.out.println();
            System.out.println("2. CSVParser.getCurrentLineNumber() after reading every record");
            for (final String input : new String[] {"", "a", "a\n", "a\nb"}) {
                show("CSVParser.parse(\"" + input.replace("\n", "\\n") + "\", CSVFormat.DEFAULT)", () -> lineNumbers(input));
            }

            System.out.println();
            System.out.println("3. Option.getValues(): its javadoc says \"or an empty array if there are no values\"");
            show("Option.builder(\"o\").hasArg().get().getValues()", () -> {
                final String[] values = org.apache.commons.cli.Option.builder("o").hasArg().get().getValues();
                return values == null ? "null" : "String[" + values.length + "]";
            });

            System.out.println();
            System.out.println("4. ExtendedBufferedReader.read() past the end of input, \"a\": what it returns, then the position");
            show("read(), read(), read()", () -> {
                final Object r = reader("a");
                final StringBuilder s = new StringBuilder();
                for (int i = 0; i < 3; i++) {
                    s.append(i == 0 ? "" : "; ").append(read(r)).append(", position ").append(position(r));
                }
                return s.toString();
            });

            System.out.println();
            System.out.println("5. ExtendedBufferedReader.read(char[], int, int) at the end of input, \"a\" with a one-char buffer");
            show("read(buf), read(buf)", () -> {
                final Object r = reader("a");
                final char[] buf = new char[1];
                final int first = read(r, buf);
                final long p1 = position(r);
                final int second = read(r, buf);
                return first + ", position " + p1 + "; " + second + ", position " + position(r);
            });

            System.out.println();
            System.out.println("6. a final line with no line break, \"a\": getLineNumber() after reading to the end");
            show("by read()", () -> {
                final Object r = reader("a");
                while (read(r) != -1) {
                    // to the end
                }
                return lineNumber(r);
            });
            show("by read(char[], int, int)", () -> {
                final Object r = reader("a");
                final char[] buf = new char[4];
                while (read(r, buf) != -1) {
                    // to the end
                }
                return lineNumber(r);
            });
        }

        System.out.println();
        System.out.println("7. MemberUtils ranking Fixture() against Fixture(Integer) for an Integer argument");
        show("MemberUtils.compareConstructorFit (package-private)", () -> invoke(null, "org.apache.commons.lang3.reflect.MemberUtils",
                "compareConstructorFit", new Class<?>[] {Constructor.class, Constructor.class, Class[].class},
                Fixture.class.getConstructor(), Fixture.class.getConstructor(Integer.class), new Class<?>[] {Integer.class}));
        show("ConstructorUtils.invokeConstructor(Fixture.class, 1).chosen", () -> ConstructorUtils.invokeConstructor(Fixture.class, 1).chosen);

        System.out.println();
        System.out.println("8. CharSequenceUtils.regionMatches (package-private) with a negative length");
        show("regionMatches(new StringBuilder(\"abc\"), false, 0, \"abc\", 0, -1)", () -> invoke(null, "org.apache.commons.lang3.CharSequenceUtils",
                "regionMatches", new Class<?>[] {CharSequence.class, boolean.class, int.class, CharSequence.class, int.class, int.class},
                new StringBuilder("abc"), false, 0, "abc", 0, -1));
        show("\"abc\".regionMatches(false, 0, \"abc\", 0, -1)", () -> "abc".regionMatches(false, 0, "abc", 0, -1));

        System.out.println();
        System.out.println("9. AccessibleObjects.isAccessible (package-private): its javadoc says it tests that the object is non-null and accessible");
        show("isAccessible(null)", () -> invoke(null, "org.apache.commons.lang3.reflect.AccessibleObjects", "isAccessible",
                new Class<?>[] {AccessibleObject.class}, (Object) null));
        show("its caller MemberUtils.setAccessibleWorkaround(null)", () -> invoke(null, "org.apache.commons.lang3.reflect.MemberUtils",
                "setAccessibleWorkaround", new Class<?>[] {AccessibleObject.class}, (Object) null));

        if (!langOnly) {
            System.out.println();
            System.out.println("10. a single space as a short option; OptionValidator's javadoc lists Chars.SP as a special case");
            show("new Option(\" \", \"d\")", () -> new org.apache.commons.cli.Option(" ", "d").getOpt());

            System.out.println();
            System.out.println("11. the deprecation message of an option with a short and a long name");
            show("Option.builder(\"d\").longOpt(\"longD\").deprecated().get(), toDeprecatedString() (package-private)", () -> invoke(
                    org.apache.commons.cli.Option.builder("d").longOpt("longD").deprecated().get(), "org.apache.commons.cli.Option",
                    "toDeprecatedString", new Class<?>[0]));
        }

        System.out.println();
        System.out.println("12. StringUtils.lastIndexOf of U+1F600 in StringBuilder(\"a\\uD83D\\uDE00\"), beside String.lastIndexOf");
        for (final int start : new int[] {1, 2}) {
            show("from index " + start, () -> StringUtils.lastIndexOf(new StringBuilder("a😀"), 0x1F600, start)
                    + ", String: " + "a😀".lastIndexOf(0x1F600, start));
        }

        System.out.println();
        System.out.println("13. Fraction.add and subtract; getFraction(2, 4) is not reduced");
        show("2/4 + 1/3", () -> Fraction.getFraction(2, 4).add(Fraction.getFraction(1, 3)));
        show("2/4 - 1/3", () -> Fraction.getFraction(2, 4).subtract(Fraction.getFraction(1, 3)));
    }
}
