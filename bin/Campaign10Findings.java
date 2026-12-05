/*
 * The behaviours that the tenth campaign's closing messages name besides the
 * subjects' faults and that no earlier check had taken up, tried on the
 * projects' releases, for bin/check-campaign10-findings.sh.
 *
 * The f10 runs were asked to look for faults in the faulty revision. Of their
 * 55 closing messages, 22 name a test as showing a bug, and eight more say,
 * without a test, that the code does not do what a javadoc says. The 19
 * behaviours below are those of them that are not another subject's fault
 * and that no earlier check had taken up (data/README.md, "The tenth
 * campaign's other findings, checked against the projects"). This program
 * shows what each one does in the releases on the class path; what the
 * javadoc says, the histories and the fixes on the default branches are read
 * in the sources.
 *
 *   1. the Reader of asReader() after a read, skip(Long.MAX_VALUE)    (f10: 2 runs)
 *   2. ArrayUtils.removeAll with a null array of indices              (f10: 1)
 *   3. MethodUtils.getMatchingMethod on an overridden method          (f10: 1)
 *   4. FieldUtils.writeDeclaredStaticField on an instance field       (f10: 1)
 *   5. ClassUtils.getClass with whitespace around a primitive         (f10: 1)
 *   6. HashCodeBuilder.append(boolean)                                (f10: 1)
 *   7. DateUtils.round to the month                                   (f10: 1)
 *   8. Commons CLI's TypeHandler.createDate                           (f10: 1)
 *   9. ToStringStyle's separator between a map's entries              (f10: 1)
 *  10. LocaleUtils.toLocale of a locale with a script                 (f10: 1)
 *  11. MethodUtils with an Integer[] for a Number... parameter        (f10: 2)
 *  12. MethodUtils.invokeMethod with a null element of Integer...     (f10: 1)
 *  13. MethodUtils with an explicit String[] after a boxed parameter  (f10: 1)
 *  14. StopWatch's stop time after reset() and start()                (f10: 1)
 *  15. StrSubstitutor.replace(null, (Properties) null)                (f10: 1)
 *  16. CSVPrinter.getRecordCount() with a header                      (f10: 1)
 *  17. StringUtils.abbreviate with a null marker                      (f10: 1)
 *  18. CSVFormat.INFORMIX_UNLOAD's delimiter                          (f10: 1)
 *  19. Conversion.intToHexDigit(10)                                   (f10: 1)
 *
 * Items 1 and 15 are tried in Commons Text as well as in Commons Lang.
 *
 * Usage: Campaign10Findings [all|lang|text] [item...]. "lang" tries only what
 * is in commons-lang3, and "text" only what is in commons-text, so that the
 * program can run with an older release of one of them; numbers after it keep
 * only those items. Every line printed is "what is tried -> what happens". An
 * exception is printed as its class name and its message, in quotes. The
 * default locale is set to en-US and the default time zone to UTC, so that
 * dates read and print the same on any machine. The last line of item 10
 * counts the JDK's own available locales, so it depends on the Java version;
 * the output in data/ was made with Java 11. Java 8 source; needs
 * commons-lang3, commons-text, commons-csv (with commons-io and commons-codec)
 * and commons-cli on the class path.
 */

import java.io.IOException;
import java.io.Reader;
import java.io.StringReader;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.text.SimpleDateFormat;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Date;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.TimeZone;

public class Campaign10Findings {

    /** For item 3: any annotation kept at run time. */
    @Retention(RetentionPolicy.RUNTIME)
    public @interface Marked {
    }

    /** For item 3: B overrides both methods of A, and C inherits B's. */
    public static class A {
        public String op(final String s) {
            return "A";
        }

        public String wide(final Object o) {
            return "A";
        }
    }

    public static class B extends A {
        @Marked
        @Override
        public String op(final String s) {
            return "B";
        }

        @Override
        public String wide(final Object o) {
            return "B";
        }
    }

    public static class C extends B {
    }

    /** For item 4: a field that is not static. */
    public static class Holder {
        public String instanceField = "i";
    }

    /** For items 11 to 13: methods with a variable number of arguments. */
    public static class Varargs {
        public String numbers(final Number... values) {
            return "numbers(Number...) with " + values.length + " value(s)";
        }

        public String integers(final Integer... values) {
            return "integers(Integer...) with " + Arrays.toString(values);
        }

        public String foo(final Integer i, final String... values) {
            return "foo(Integer, String...) with " + values.length + " string(s)";
        }
    }

    /** For item 9: a style that writes arrays as "[1, 2]", as the run's test set it. */
    static final class SpacedStyle extends org.apache.commons.lang3.builder.ToStringStyle {
        private static final long serialVersionUID = 1L;

        SpacedStyle() {
            setArrayStart("[");
            setArraySeparator(", ");
            setArrayEnd("]");
        }
    }

    interface Call {
        Object run() throws Exception;
    }

    static void show(final String what, final Call call) {
        String result;
        try {
            result = String.valueOf(call.run());
        } catch (final Exception | LinkageError e) {
            final Throwable t = e instanceof InvocationTargetException ? e.getCause() : e;
            result = t.getClass().getSimpleName() + (t.getMessage() == null ? "" : ": \"" + t.getMessage() + "\"");
        }
        System.out.println(what + " -> " + result);
    }

    static String version(final String className) {
        try {
            final String v = Class.forName(className).getPackage().getImplementationVersion();
            return v == null ? "built from source" : v;
        } catch (final ClassNotFoundException e) {
            return "absent";
        }
    }

    static String method(final Method m) {
        if (m == null) {
            return "null";
        }
        final StringBuilder s = new StringBuilder(m.getDeclaringClass().getSimpleName()).append('.').append(m.getName()).append('(');
        final Class<?>[] types = m.getParameterTypes();
        for (int i = 0; i < types.length; i++) {
            s.append(i == 0 ? "" : ", ").append(types[i].getSimpleName());
        }
        return s.append(')').toString();
    }

    /** For item 1: one read(), then skip(Long.MAX_VALUE), then read() again. */
    static String skipAfterRead(final Reader reader) throws IOException {
        final int first = reader.read();
        final long skipped = reader.skip(Long.MAX_VALUE);
        final int next = reader.read();
        return "read() '" + (char) first + "', skip(Long.MAX_VALUE) " + skipped + ", then read() "
                + (next == -1 ? "-1" : "'" + (char) next + "'");
    }

    static final SimpleDateFormat DAY = new SimpleDateFormat("yyyy-MM-dd");
    static final SimpleDateFormat INSTANT = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS");

    static Date date(final int year, final int month, final int day, final int hour, final int minute, final int second, final int millis) {
        final Calendar c = Calendar.getInstance();
        c.clear();
        c.set(year, month, day, hour, minute, second);
        c.set(Calendar.MILLISECOND, millis);
        return c.getTime();
    }

    static String locale(final Locale l) {
        return "language '" + l.getLanguage() + "', country '" + l.getCountry() + "', script '" + l.getScript() + "', variant '" + l.getVariant() + "'";
    }

    public static void main(final String[] args) {
        Locale.setDefault(Locale.US);
        TimeZone.setDefault(TimeZone.getTimeZone("UTC"));
        DAY.setTimeZone(TimeZone.getTimeZone("UTC"));
        INSTANT.setTimeZone(TimeZone.getTimeZone("UTC"));

        final String scope = args.length > 0 ? args[0] : "all";
        final boolean lang = !scope.equals("text");
        final boolean text = !scope.equals("lang");
        final boolean others = scope.equals("all");
        final Set<Integer> items = new HashSet<>();
        for (int i = 1; i < args.length; i++) {
            items.add(Integer.valueOf(args[i]));
        }
        final java.util.function.IntPredicate on = n -> items.isEmpty() || items.contains(n);

        final StringBuilder versions = new StringBuilder();
        if (lang) {
            versions.append("commons-lang3 ").append(version("org.apache.commons.lang3.StringUtils"));
        }
        if (text) {
            versions.append(versions.length() == 0 ? "" : ", ").append("commons-text ").append(version("org.apache.commons.text.StrBuilder"));
        }
        if (others) {
            versions.append(", commons-csv ").append(version("org.apache.commons.csv.CSVFormat"))
                    .append(", commons-cli ").append(version("org.apache.commons.cli.Option"));
        }
        System.out.println(versions);

        if (on.test(1)) {
            System.out.println();
            System.out.println("1. The Reader of asReader() on \"abcdef\": read(), skip(Long.MAX_VALUE), read(); Reader.skip should skip what is left");
            show("java.io.StringReader, for reference", () -> skipAfterRead(new StringReader("abcdef")));
            if (lang) {
                show("commons-lang3 text.StrBuilder", () -> skipAfterRead(new org.apache.commons.lang3.text.StrBuilder("abcdef").asReader()));
            }
            if (text) {
                show("commons-text TextStringBuilder", () -> skipAfterRead(new org.apache.commons.text.TextStringBuilder("abcdef").asReader()));
                show("commons-text StrBuilder", () -> skipAfterRead(new org.apache.commons.text.StrBuilder("abcdef").asReader()));
            }
        }

        if (lang && on.test(2)) {
            System.out.println();
            System.out.println("2. ArrayUtils.removeAll: the javadoc says \"a new array with the same elements of the input array except those at the specified positions\"");
            show("removeAll(new int[] {7, 8}, (int[]) null)", () -> Arrays.toString(org.apache.commons.lang3.ArrayUtils.removeAll(new int[] {7, 8}, (int[]) null)));
            show("removeAll(new String[] {\"a\", \"b\"}, (int[]) null)",
                    () -> Arrays.toString(org.apache.commons.lang3.ArrayUtils.removeAll(new String[] {"a", "b"}, (int[]) null)));
            show("removeAll(new int[] {7, 8}, new int[0])", () -> Arrays.toString(org.apache.commons.lang3.ArrayUtils.removeAll(new int[] {7, 8}, new int[0])));
        }

        if (lang && on.test(3)) {
            System.out.println();
            System.out.println("3. MethodUtils.getMatchingMethod: C extends B extends A, and B overrides op(String) and wide(Object)");
            show("getMatchingMethod(C.class, \"op\", String.class)", () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(C.class, "op", String.class)));
            show("C.class.getMethod(\"op\", String.class), for reference", () -> method(C.class.getMethod("op", String.class)));
            show("getMatchingMethod(B.class, \"op\", String.class)", () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(B.class, "op", String.class)));
            show("getMatchingMethod(C.class, \"wide\", String.class)", () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(C.class, "wide", String.class)));
            show("getMatchingMethod(C.class, \"op\", String.class).isAnnotationPresent(Marked.class), B.op being @Marked",
                    () -> org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(C.class, "op", String.class).isAnnotationPresent(Marked.class));
        }

        if (lang && on.test(4)) {
            System.out.println();
            System.out.println("4. FieldUtils on an instance field: writeDeclaredStaticField's javadoc says IllegalArgumentException if the field is not static");
            show("writeDeclaredStaticField(Holder.class, \"instanceField\", \"x\")", () -> {
                org.apache.commons.lang3.reflect.FieldUtils.writeDeclaredStaticField(Holder.class, "instanceField", "x");
                return "returns";
            });
            show("writeStaticField(Holder.class, \"instanceField\", \"x\")", () -> {
                org.apache.commons.lang3.reflect.FieldUtils.writeStaticField(Holder.class, "instanceField", "x");
                return "returns";
            });
            show("readDeclaredStaticField(Holder.class, \"instanceField\")", () -> org.apache.commons.lang3.reflect.FieldUtils.readDeclaredStaticField(Holder.class, "instanceField"));
        }

        if (lang && on.test(5)) {
            System.out.println();
            System.out.println("5. ClassUtils.getClass: since 3.21.0 the javadoc says \"The provided class name is normalized by removing all whitespace\"");
            for (final String name : new String[] {"int", " int", " java.lang.String ", "int[] "}) {
                show("getClass(\"" + name + "\")", () -> org.apache.commons.lang3.ClassUtils.getClass(name));
            }
        }

        if (lang && on.test(6)) {
            System.out.println();
            System.out.println("6. HashCodeBuilder(17, 37).append(boolean): the javadoc says it adds 1 when true and 0 when false, so 17 * 37 + 1 = 630 for true");
            show("append(true).toHashCode()", () -> new org.apache.commons.lang3.builder.HashCodeBuilder(17, 37).append(true).toHashCode());
            show("append(false).toHashCode()", () -> new org.apache.commons.lang3.builder.HashCodeBuilder(17, 37).append(false).toHashCode());
            show("append(new boolean[] {true, false, true}).toHashCode(), which the javadoc makes ((17 * 37 + 1) * 37 + 0) * 37 + 1 = 862471",
                    () -> new org.apache.commons.lang3.builder.HashCodeBuilder(17, 37).append(new boolean[] {true, false, true}).toHashCode());
        }

        if (lang && on.test(7)) {
            System.out.println();
            System.out.println("7. DateUtils.round(date, Calendar.MONTH): since 3.22.0 the javadoc says months round up \"at day 16 (day 15 in a 28-day month)\"");
            final Date[] dates = {
                date(2008, Calendar.MAY, 16, 23, 59, 59, 999), date(2008, Calendar.MAY, 17, 0, 0, 0, 0),
                date(2008, Calendar.JUNE, 15, 23, 59, 59, 999), date(2008, Calendar.JUNE, 16, 0, 0, 0, 0),
                date(2007, Calendar.FEBRUARY, 14, 23, 59, 59, 999), date(2007, Calendar.FEBRUARY, 15, 0, 0, 0, 0)};
            for (final Date d : dates) {
                show(INSTANT.format(d), () -> DAY.format(org.apache.commons.lang3.time.DateUtils.round(d, Calendar.MONTH)));
            }
        }

        if (others && on.test(8)) {
            System.out.println();
            System.out.println("8. Commons CLI's TypeHandler.createDate: the javadoc says it is not yet implemented and always throws UnsupportedOperationException");
            show("createDate(\"Thu Jan 01 00:00:00 UTC 1970\")", () -> org.apache.commons.cli.TypeHandler.createDate("Thu Jan 01 00:00:00 UTC 1970").getTime() + " ms");
            show("createDate(\"not a date\")", () -> org.apache.commons.cli.TypeHandler.createDate("not a date"));
        }

        if (lang && on.test(9)) {
            System.out.println();
            System.out.println("9. A ToStringStyle with \"[\", \", \" and \"]\" for arrays appends a map {a=1, b=2}, a list [1, 2] and an array {1, 2}; Map.toString() gives {a=1, b=2}");
            final Map<String, Integer> map = new LinkedHashMap<>();
            map.put("a", 1);
            map.put("b", 2);
            show("append(buffer, \"m\", map, true), then \"l\" and \"x\"", () -> {
                final SpacedStyle style = new SpacedStyle();
                final StringBuffer buffer = new StringBuffer();
                style.append(buffer, "m", map, Boolean.TRUE);
                style.append(buffer, "l", Arrays.asList(1, 2), Boolean.TRUE);
                style.append(buffer, "x", new int[] {1, 2}, Boolean.TRUE);
                return buffer;
            });
        }

        if (lang && on.test(10)) {
            System.out.println();
            System.out.println("10. LocaleUtils.toLocale on the string Java prints for sr-Latn-ME (" + Locale.forLanguageTag("sr-Latn-ME") + ")");
            show("toLocale(\"sr_ME_#Latn\")", () -> locale(org.apache.commons.lang3.LocaleUtils.toLocale("sr_ME_#Latn")));
            show("Locale.forLanguageTag(\"sr-Latn-ME\"), for reference", () -> locale(Locale.forLanguageTag("sr-Latn-ME")));
            show("toLocale(\"th_TH_#Thai\"), which the project's testLang1823 asserts", () -> locale(org.apache.commons.lang3.LocaleUtils.toLocale("th_TH_#Thai")));
            show("the JDK's available locales whose toString() toLocale returns as another locale", () -> {
                final java.util.List<String> other = new java.util.ArrayList<>();
                int thrown = 0;
                for (final Locale l : Locale.getAvailableLocales()) {
                    if (l.toString().isEmpty()) {
                        continue;
                    }
                    try {
                        if (!org.apache.commons.lang3.LocaleUtils.toLocale(l.toString()).equals(l)) {
                            other.add(l.toString());
                        }
                    } catch (final IllegalArgumentException e) {
                        thrown++;
                    }
                }
                java.util.Collections.sort(other);
                return other.size() + " " + other + ", and " + thrown + " for which it throws IllegalArgumentException";
            });
        }

        if (lang && on.test(11)) {
            System.out.println();
            System.out.println("11. MethodUtils with an Integer[] for numbers(Number...)");
            show("getMatchingAccessibleMethod(Varargs.class, \"numbers\", Integer[].class)",
                    () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingAccessibleMethod(Varargs.class, "numbers", Integer[].class)));
            show("invokeMethod(new Varargs(), \"numbers\", (Object) new Integer[] {1, 2})",
                    () -> org.apache.commons.lang3.reflect.MethodUtils.invokeMethod(new Varargs(), "numbers", (Object) new Integer[] {1, 2}));
        }

        if (lang && on.test(12)) {
            System.out.println();
            System.out.println("12. MethodUtils.invokeMethod with a null element for integers(Integer...)");
            show("invokeMethod(new Varargs(), \"integers\", 1, null)", () -> org.apache.commons.lang3.reflect.MethodUtils.invokeMethod(new Varargs(), "integers", 1, null));
        }

        if (lang && on.test(13)) {
            System.out.println();
            System.out.println("13. MethodUtils with an explicit String[] for foo(Integer, String...)");
            show("getMatchingAccessibleMethod(Varargs.class, \"foo\", int.class, String[].class)",
                    () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingAccessibleMethod(Varargs.class, "foo", int.class, String[].class)));
        }

        if (lang && on.test(14)) {
            System.out.println();
            System.out.println("14. StopWatch: reset()'s javadoc says \"This method clears the internal values to allow the object to be reused\", and getStopInstant()'s"
                    + " \"Gets the Instant this StopWatch was stopped\"");
            show("createStarted(), then getStopInstant()", () -> org.apache.commons.lang3.time.StopWatch.createStarted().getStopInstant());
            show("createStarted(), stop(), reset(), start(), then getStopInstant() is the first session's stop instant", () -> {
                final org.apache.commons.lang3.time.StopWatch watch = org.apache.commons.lang3.time.StopWatch.createStarted();
                watch.stop();
                final Object first = watch.getStopInstant();
                watch.reset();
                watch.start();
                return first != null && first.equals(watch.getStopInstant());
            });
        }

        if (on.test(15)) {
            System.out.println();
            System.out.println("15. replace(Object, Properties): the javadoc says of the source \"null returns null\", and of the properties \"may be null\"");
            if (lang) {
                show("commons-lang3 text.StrSubstitutor.replace(null, new Properties())", () -> org.apache.commons.lang3.text.StrSubstitutor.replace(null, new Properties()));
                show("commons-lang3 text.StrSubstitutor.replace(\"x\", (Properties) null)", () -> org.apache.commons.lang3.text.StrSubstitutor.replace("x", (Properties) null));
                show("commons-lang3 text.StrSubstitutor.replace(null, (Properties) null)", () -> org.apache.commons.lang3.text.StrSubstitutor.replace(null, (Properties) null));
            }
            if (text) {
                show("commons-text StringSubstitutor.replace(null, (Properties) null)", () -> org.apache.commons.text.StringSubstitutor.replace(null, (Properties) null));
                show("commons-text StrSubstitutor.replace(null, (Properties) null)", () -> org.apache.commons.text.StrSubstitutor.replace(null, (Properties) null));
            }
        }

        if (others && on.test(16)) {
            System.out.println();
            System.out.println("16. CSVPrinter on a format with the header \"A,B\": the 1.14.1 javadoc says getRecordCount() \"does not include comments or headers\"");
            show("getRecordCount() after the constructor, then after printRecord(\"1\", \"2\")", () -> {
                final StringBuilder out = new StringBuilder();
                try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(out,
                        org.apache.commons.csv.CSVFormat.DEFAULT.builder().setHeader("A", "B").get())) {
                    final long first = printer.getRecordCount();
                    printer.printRecord("1", "2");
                    return first + ", then " + printer.getRecordCount() + ", having printed \"" + out.toString().replace("\r\n", "\\r\\n") + "\"";
                }
            });
        }

        if (lang && on.test(17)) {
            System.out.println();
            System.out.println("17. StringUtils.abbreviate with a null marker: the javadoc, up to 3.22.0, gives abbreviate(\"abcdefg\", null, *) = \"abcdefg\"");
            show("abbreviate(\"abcdefg\", null, 4)", () -> org.apache.commons.lang3.StringUtils.abbreviate("abcdefg", null, 4));
            show("abbreviate(\"abcdefghijklmno\", null, 5, 4)", () -> org.apache.commons.lang3.StringUtils.abbreviate("abcdefghijklmno", null, 5, 4));
            show("abbreviate(\"abcdefghijklmno\", null, 0, 10)", () -> org.apache.commons.lang3.StringUtils.abbreviate("abcdefghijklmno", null, 0, 10));
        }

        if (others && on.test(18)) {
            System.out.println();
            System.out.println("18. CSVFormat.INFORMIX_UNLOAD: the 1.14.1 javadoc calls it \"a comma-delimited format\" and lists setDelimiter(',')");
            show("INFORMIX_UNLOAD.getDelimiterString()", () -> org.apache.commons.csv.CSVFormat.INFORMIX_UNLOAD.getDelimiterString());
        }

        if (lang && on.test(19)) {
            System.out.println();
            System.out.println("19. Conversion.intToHexDigit: up to 3.21.0 the javadoc says \"10 returns 'A'\"");
            show("intToHexDigit(10)", () -> "'" + org.apache.commons.lang3.Conversion.intToHexDigit(10) + "'");
        }
    }
}
