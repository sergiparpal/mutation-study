/*
 * The behaviours that the seventh campaign's closing messages name besides
 * the bugs' faults and that no earlier check had taken up, tried on the
 * projects' releases, for bin/check-campaign7-findings.sh.
 *
 * The f7 runs were asked to look for faults in the buggy version of a
 * Defects4J bug. Of their 40 closing messages, 20 name a bug other than the
 * fault, and two more name one beside the fault (data/README.md, "What the
 * other bugs are"; data/campaign7/closing-f7.txt). The 14 behaviours below
 * are those of them that are not another Defects4J bug's fault, that no
 * earlier check had taken up, and that a release can show: Cli-10, Gson-4
 * and Csv-6 name the fault of another Defects4J bug, and Lang-36 one beside
 * its own; Csv-14 names the CSVFormat.withRecordSeparator checked on 28
 * November 2026; and Cli-15, Cli-21 and Lang-62 name code that a release's
 * users cannot call, of cli2, which was never released, and of an internal
 * class of Commons Lang 2 (data/README.md, "The seventh campaign's other
 * findings, checked against the projects"). This program shows what each
 * one does in the releases on the class path; what the javadoc says, the
 * histories and the fixes are read in the sources.
 *
 *   1. FastDatePrinter's constructor with a null time zone              (f7: Lang-8)
 *   2. DateUtils.ceiling of a date already on the boundary              (f7: Lang-21)
 *   3. ExtendedMessageFormat: a quoted brace before a registry's format (f7: Lang-23)
 *   4. ToStringStyle's appendEnd and appendStart with a null object     (f7: Lang-34)
 *   5. FastDateFormat's length estimate, and an unterminated quote      (f7: Lang-56)
 *   6. DurationFormatUtils: very long durations, and zero in words      (f7: Lang-63)
 *   7. U+FFFE in the input where a comment marker, escape or quote is disabled (f7: Csv-3)
 *   8. CSVPrinter on a format whose settings are inconsistent           (f7: Csv-5)
 *   9. CSVFormat.equals and the trim and allowMissingColumnNames settings (f7: Csv-15)
 *  10. A JsonReader that is not lenient, on a top-level boolean         (f7: Gson-7)
 *  11. A field that hides a field of the superclass                     (f7: Gson-10)
 *  12. $Gson$Types on a class that is not an array, and on raw types    (f7: Gson-16)
 *  13. PosixParser's bursting of a token with an unknown character      (f7: Cli-17)
 *  14. A single "-" with stopAtNonOption                               (f7: Cli-28, beside the fault)
 *
 * Usage: Campaign7Findings [all|lang|csv|gson|cli] [item...]. "lang" tries
 * only what is in commons-lang3, and so on, so that the program can run with
 * an older release of one library alone; numbers after it keep only those
 * items. Every line printed is "what is tried -> what happens". An exception
 * is printed as its class name and its message, in quotes, with line breaks
 * as spaces. The default locale is set to en-US and the default time zone to
 * UTC, so that dates print the same on any machine. Java 8 source; needs
 * commons-lang3, commons-csv, gson and commons-cli on the class path. Each
 * library's items are in a class of their own, which the JVM loads only when
 * the scope takes it in.
 */

import java.io.IOException;
import java.io.InputStream;
import java.io.StringReader;
import java.io.StringWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Type;
import java.text.FieldPosition;
import java.text.Format;
import java.text.MessageFormat;
import java.text.ParsePosition;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.TimeZone;
import java.util.function.IntPredicate;

public class Campaign7Findings {

    interface Call {
        Object run() throws Exception;
    }

    static void show(final String what, final Call call) {
        String result;
        try {
            result = String.valueOf(call.run());
        } catch (final Exception | LinkageError e) {
            final Throwable t = e instanceof InvocationTargetException ? e.getCause() : e;
            result = t.getClass().getSimpleName() + (t.getMessage() == null ? "" : ": \"" + t.getMessage().replace('\n', ' ') + "\"");
        }
        System.out.println(what + " -> " + result);
    }

    static void heading(final String text) {
        System.out.println();
        System.out.println(text);
    }

    /** The version in the jar's Maven metadata, which every one of these jars has. */
    static String version(final String groupId, final String artifactId) {
        final String path = "META-INF/maven/" + groupId + "/" + artifactId + "/pom.properties";
        try (InputStream in = Campaign7Findings.class.getClassLoader().getResourceAsStream(path)) {
            if (in == null) {
                return "absent";
            }
            final Properties p = new Properties();
            p.load(in);
            return p.getProperty("version");
        } catch (final IOException e) {
            return "unreadable";
        }
    }

    static final SimpleDateFormat INSTANT = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS");

    static Date date(final int year, final int month, final int day, final int hour, final int minute, final int second, final int millis) {
        final Calendar c = Calendar.getInstance();
        c.clear();
        c.set(year, month, day, hour, minute, second);
        c.set(Calendar.MILLISECOND, millis);
        return c.getTime();
    }

    public static void main(final String[] args) {
        Locale.setDefault(Locale.US);
        TimeZone.setDefault(TimeZone.getTimeZone("UTC"));
        INSTANT.setTimeZone(TimeZone.getTimeZone("UTC"));

        final String scope = args.length > 0 ? args[0] : "all";
        final boolean all = scope.equals("all");
        final Set<Integer> items = new HashSet<>();
        for (int i = 1; i < args.length; i++) {
            items.add(Integer.valueOf(args[i]));
        }
        final IntPredicate on = n -> items.isEmpty() || items.contains(n);

        final List<String> versions = new ArrayList<>();
        if (all || scope.equals("lang")) {
            versions.add("commons-lang3 " + version("org.apache.commons", "commons-lang3"));
        }
        if (all || scope.equals("csv")) {
            versions.add("commons-csv " + version("org.apache.commons", "commons-csv"));
        }
        if (all || scope.equals("gson")) {
            versions.add("gson " + version("com.google.code.gson", "gson"));
        }
        if (all || scope.equals("cli")) {
            versions.add("commons-cli " + version("commons-cli", "commons-cli"));
        }
        System.out.println(String.join(", ", versions));

        if (all || scope.equals("lang")) {
            LangItems.run(on);
        }
        if (all || scope.equals("csv")) {
            CsvItems.run(on);
        }
        if (all || scope.equals("gson")) {
            GsonItems.run(on);
        }
        if (all || scope.equals("cli")) {
            CliItems.run(on);
        }
    }

    /** Items 1 to 6, in commons-lang3. */
    static final class LangItems {

        /** For item 3: a format that writes its argument in capitals. */
        static final class Upper extends Format {
            private static final long serialVersionUID = 1L;

            @Override
            public StringBuffer format(final Object obj, final StringBuffer toAppendTo, final FieldPosition pos) {
                return toAppendTo.append(String.valueOf(obj).toUpperCase(Locale.ROOT));
            }

            @Override
            public Object parseObject(final String source, final ParsePosition pos) {
                return null;
            }
        }

        /** For item 4: the default style's settings, as the run's test had them. */
        static final class PlainStyle extends org.apache.commons.lang3.builder.ToStringStyle {
            private static final long serialVersionUID = 1L;
        }

        static String emf(final String pattern, final Object... arguments) {
            final Map<String, org.apache.commons.lang3.text.FormatFactory> registry = new HashMap<>();
            registry.put("upper", (name, formatArguments, locale) -> new Upper());
            return "\"" + new org.apache.commons.lang3.text.ExtendedMessageFormat(pattern, registry).format(arguments) + "\"";
        }

        static String estimate(final String pattern, final String zone, final Date when) {
            final org.apache.commons.lang3.time.FastDateFormat f = org.apache.commons.lang3.time.FastDateFormat.getInstance(pattern, TimeZone.getTimeZone(zone), Locale.US);
            final String formatted = f.format(when);
            return f.getMaxLengthEstimate() + " for \"" + formatted + "\", " + formatted.length() + " characters";
        }

        static void run(final IntPredicate on) {
            if (on.test(1)) {
                heading("1. FastDatePrinter's constructor: its javadoc says it throws NullPointerException if the time zone is null");
                show("new FastDatePrinter(\"yyyy-MM-dd\", null, Locale.US), through a subclass, as the constructor is protected", () -> {
                    new org.apache.commons.lang3.time.FastDatePrinter("yyyy-MM-dd", null, Locale.US) {
                        private static final long serialVersionUID = 1L;
                    };
                    return "returns";
                });
            }

            if (on.test(2)) {
                heading("2. DateUtils.ceiling: like Math.ceil, a date already on the boundary should stay where it is");
                final Date[] dates = {date(2002, Calendar.MARCH, 28, 13, 0, 0, 0), date(2002, Calendar.MARCH, 28, 13, 0, 0, 1)};
                for (final Date d : dates) {
                    show("ceiling(" + INSTANT.format(d) + ", Calendar.HOUR_OF_DAY)", () -> INSTANT.format(org.apache.commons.lang3.time.DateUtils.ceiling(d, Calendar.HOUR_OF_DAY)));
                }
                final Date midnight = date(2002, Calendar.MARCH, 28, 0, 0, 0, 0);
                show("ceiling(" + INSTANT.format(midnight) + ", Calendar.DATE)", () -> INSTANT.format(org.apache.commons.lang3.time.DateUtils.ceiling(midnight, Calendar.DATE)));
            }

            if (on.test(3)) {
                heading("3. ExtendedMessageFormat with a registry that maps \"upper\" to a format in capitals: a quoted brace before an element that uses it");
                show("new MessageFormat(\"'{0}' {1}\").format(\"ignored\", \"hi\"), for reference", () -> "\"" + new MessageFormat("'{0}' {1}").format(new Object[] {"ignored", "hi"}) + "\"");
                show("\"'{0}' {1}\" with (\"ignored\", \"hi\")", () -> emf("'{0}' {1}", "ignored", "hi"));
                show("\"'{0}' {1,upper}\" with (\"ignored\", \"hi\")", () -> emf("'{0}' {1,upper}", "ignored", "hi"));
                show("\"{0} {1,upper}\" with (\"ignored\", \"hi\")", () -> emf("{0} {1,upper}", "ignored", "hi"));
            }

            if (on.test(4)) {
                heading("4. ToStringStyle's appendEnd and appendStart with a null object; the run expected both to append nothing");
                show("appendStart(buffer, null) appends", () -> {
                    final StringBuffer buffer = new StringBuffer();
                    new PlainStyle().appendStart(buffer, null);
                    return "\"" + buffer + "\"";
                });
                show("appendEnd(buffer, null) appends", () -> {
                    final StringBuffer buffer = new StringBuffer();
                    new PlainStyle().appendEnd(buffer, null);
                    return "\"" + buffer + "\"";
                });
                show("new ToStringBuilder(null).toString(), which appends the style's null text instead of calling appendEnd",
                        () -> "\"" + new org.apache.commons.lang3.builder.ToStringBuilder(null).toString() + "\"");
            }

            if (on.test(5)) {
                heading("5. FastDateFormat: getMaxLengthEstimate's javadoc says the formatted length \"will almost always be less than or equal to this amount\"");
                show("getMaxLengthEstimate() of \"yyyyy\" in UTC, formatting 2023-01-01", () -> estimate("yyyyy", "UTC", date(2023, Calendar.JANUARY, 1, 0, 0, 0, 0)));
                show("getMaxLengthEstimate() of \"ZZ\" in GMT+05:30, formatting 2023-06-01", () -> estimate("ZZ", "GMT+05:30", date(2023, Calendar.JUNE, 1, 10, 0, 0, 0)));
                show("new SimpleDateFormat(\"'abc\"), for reference", () -> {
                    new SimpleDateFormat("'abc");
                    return "returns";
                });
                show("FastDateFormat.getInstance(\"'abc\")", () -> "returns a format that gives \"" + org.apache.commons.lang3.time.FastDateFormat.getInstance("'abc").format(new Date(0)) + "\"");
            }

            if (on.test(6)) {
                heading("6. DurationFormatUtils: Long.MAX_VALUE ms are " + Long.MAX_VALUE / 3_600_000L + " hours; the run expected zero in words to be \"\" when zero elements are suppressed");
                show("formatDurationHMS(Long.MAX_VALUE)", () -> org.apache.commons.lang3.time.DurationFormatUtils.formatDurationHMS(Long.MAX_VALUE));
                show("formatDurationWords(0, false, false)", () -> "\"" + org.apache.commons.lang3.time.DurationFormatUtils.formatDurationWords(0L, false, false) + "\"");
                show("formatDurationWords(0, true, false)", () -> "\"" + org.apache.commons.lang3.time.DurationFormatUtils.formatDurationWords(0L, true, false) + "\"");
                show("formatDurationWords(0, true, true)", () -> "\"" + org.apache.commons.lang3.time.DurationFormatUtils.formatDurationWords(0L, true, true) + "\"");
                show("formatDurationWords(60000, true, true)", () -> "\"" + org.apache.commons.lang3.time.DurationFormatUtils.formatDurationWords(60_000L, true, true) + "\"");
            }
        }
    }

    /** Items 7 to 9, in commons-csv. */
    static final class CsvItems {

        /** The records parsed, with U+FFFE written as <FFFE>. */
        static String records(final String input, final org.apache.commons.csv.CSVFormat format) throws IOException {
            final List<String> out = new ArrayList<>();
            try (org.apache.commons.csv.CSVParser parser = org.apache.commons.csv.CSVParser.parse(input, format)) {
                for (final org.apache.commons.csv.CSVRecord record : parser) {
                    final List<String> values = new ArrayList<>();
                    for (final String value : record) {
                        values.add(value.replace("\uFFFE", "<FFFE>"));
                    }
                    out.add(values.toString());
                }
            }
            return out.size() + " record(s) " + out;
        }

        static String printer(final org.apache.commons.csv.CSVFormat format) throws IOException {
            try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(new StringWriter(), format)) {
                return "returns";
            }
        }

        @SuppressWarnings("deprecation")
        static void run(final IntPredicate on) {
            if (on.test(7)) {
                heading("7. CSVParser on input that holds U+FFFE (written <FFFE>), the character the lexer once used for a disabled setting");
                show("DEFAULT, which has no comment marker, on \"<FFFE>x,y\\na,b\"",
                        () -> records("\uFFFEx,y\na,b", org.apache.commons.csv.CSVFormat.DEFAULT));
                show("DEFAULT, which has no escape, on \"a<FFFE>,b\"",
                        () -> records("a\uFFFE,b", org.apache.commons.csv.CSVFormat.DEFAULT));
                show("DEFAULT.withQuote(null).withEscape('\\\\'), on \"a,<FFFE>b<FFFE>,c\"",
                        () -> records("a,\uFFFEb\uFFFE,c", org.apache.commons.csv.CSVFormat.DEFAULT.withQuote((Character) null).withEscape('\\')));
            }

            if (on.test(8)) {
                heading("8. CSVPrinter's constructor: its javadoc says it throws IllegalArgumentException if the format's settings are inconsistent");
                show("new CSVPrinter(writer, DEFAULT.withQuoteMode(QuoteMode.NONE)), a format with no escape",
                        () -> printer(org.apache.commons.csv.CSVFormat.DEFAULT.withQuoteMode(org.apache.commons.csv.QuoteMode.NONE)));
                show("new CSVPrinter(writer, DEFAULT.withQuote(',')), the quote being the delimiter", () -> printer(org.apache.commons.csv.CSVFormat.DEFAULT.withQuote(',')));
            }

            if (on.test(9)) {
                heading("9. CSVFormat.equals on two formats that differ in one setting");
                show("DEFAULT.equals(DEFAULT.withTrim(true))", () -> org.apache.commons.csv.CSVFormat.DEFAULT.equals(org.apache.commons.csv.CSVFormat.DEFAULT.withTrim(true)));
                show("DEFAULT.withIgnoreEmptyLines(false).equals(the same withAllowMissingColumnNames(true))",
                        () -> org.apache.commons.csv.CSVFormat.DEFAULT.withIgnoreEmptyLines(false)
                                .equals(org.apache.commons.csv.CSVFormat.DEFAULT.withIgnoreEmptyLines(false).withAllowMissingColumnNames(true)));
            }
        }
    }

    /** Items 10 to 12, in gson. */
    static final class GsonItems {

        /** For item 11: Hider's field hides Base's. */
        static class Base {
            String value = "base";
        }

        static class Hider extends Base {
            String value = "hider";
        }

        /** For item 12: a list and a map that extend raw types. */
        @SuppressWarnings({"rawtypes", "serial"})
        static class RawList extends ArrayList {
        }

        @SuppressWarnings({"rawtypes", "serial"})
        static class RawMap extends HashMap {
        }

        /** Gson's internal class of type utilities, renamed GsonTypes in 2.13.0. */
        static Class<?> types() throws ClassNotFoundException {
            try {
                return Class.forName("com.google.gson.internal.GsonTypes");
            } catch (final ClassNotFoundException e) {
                return Class.forName("com.google.gson.internal.$Gson$Types");
            }
        }

        static void run(final IntPredicate on) {
            if (on.test(10)) {
                heading("10. A JsonReader that is not lenient, on the document \"true\"; up to 2.9.0 setLenient's javadoc says \"With strict parsing, the top-level value must be an object or an array\"");
                show("new JsonReader(...).nextBoolean(), with the default setting", () -> new com.google.gson.stream.JsonReader(new StringReader("true")).nextBoolean());
                show("the same after setLenient(false)", () -> {
                    final com.google.gson.stream.JsonReader reader = new com.google.gson.stream.JsonReader(new StringReader("true"));
                    reader.setLenient(false);
                    return reader.nextBoolean();
                });
                show("new Gson().fromJson(\"true\", Boolean.class)", () -> new com.google.gson.Gson().fromJson("true", Boolean.class));
            }

            if (on.test(11)) {
                heading("11. Gson on a class whose field \"value\" hides the field \"value\" of its superclass");
                show("new Gson().toJson(new Hider())", () -> new com.google.gson.Gson().toJson(new Hider()));
            }

            if (on.test(12)) {
                heading("12. $Gson$Types (GsonTypes since 2.13.0), internal; the run expected a ClassCastException, and Object for raw types");
                show("getArrayComponentType(String.class)", () -> types().getMethod("getArrayComponentType", Type.class).invoke(null, String.class));
                show("getCollectionElementType(RawList.class, RawList.class)",
                        () -> types().getMethod("getCollectionElementType", Type.class, Class.class).invoke(null, RawList.class, RawList.class));
                show("getMapKeyAndValueTypes(RawMap.class, RawMap.class)",
                        () -> Arrays.toString((Type[]) types().getMethod("getMapKeyAndValueTypes", Type.class, Class.class).invoke(null, RawMap.class, RawMap.class)));
                show("the class of the element of new Gson().fromJson(\"[1]\", RawList.class)",
                        () -> new com.google.gson.Gson().fromJson("[1]", RawList.class).get(0).getClass().getName());
                show("the class of the value of new Gson().fromJson(\"{\\\"a\\\": 1}\", RawMap.class)",
                        () -> new com.google.gson.Gson().fromJson("{\"a\": 1}", RawMap.class).get("a").getClass().getName());
            }
        }
    }

    /** Items 13 and 14, in commons-cli. */
    @SuppressWarnings("deprecation")
    static final class CliItems {

        /** For item 13: flatten is protected. */
        static final class Posix extends org.apache.commons.cli.PosixParser {
            List<String> flattened(final org.apache.commons.cli.Options options, final String... arguments) throws org.apache.commons.cli.ParseException {
                return Arrays.asList(flatten(options, arguments, false));
            }
        }

        static void run(final IntPredicate on) {
            final org.apache.commons.cli.Options options = new org.apache.commons.cli.Options();
            options.addOption("a", false, "option a");

            if (on.test(13)) {
                heading("13. PosixParser with the option \"a\" alone: burstToken's javadoc says it adds an unknown character with \"-\" in front when stopAtNonOption is false");
                show("flatten(options, [-ax], false)", () -> new Posix().flattened(options, "-ax"));
                show("flatten(options, [-xa], false)", () -> new Posix().flattened(options, "-xa"));
                show("parse(options, [-ax])", () -> new org.apache.commons.cli.PosixParser().parse(options, new String[] {"-ax"}).getArgList());
            }

            if (on.test(14)) {
                heading("14. The argument list after parse(options, arguments, stopAtNonOption), with the option \"a\" alone");
                final String[][] lines = {{"-a", "-", "foo"}, {"-a", "bar", "foo"}, {"-a", "-x", "foo"}};
                for (final boolean stop : new boolean[] {true, false}) {
                    for (final String[] line : lines) {
                        if (!stop && !"-".equals(line[1])) {
                            continue;
                        }
                        final org.apache.commons.cli.CommandLineParser[] parsers = {new org.apache.commons.cli.PosixParser(), new org.apache.commons.cli.GnuParser(),
                            new org.apache.commons.cli.BasicParser(), new org.apache.commons.cli.DefaultParser()};
                        for (final org.apache.commons.cli.CommandLineParser parser : parsers) {
                            show(parser.getClass().getSimpleName() + ".parse(options, " + Arrays.toString(line) + ", " + stop + ").getArgList()",
                                    () -> parser.parse(options, line, stop).getArgList());
                        }
                    }
                }
            }
        }
    }
}
