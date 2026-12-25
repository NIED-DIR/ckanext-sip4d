this.ckan.module('sip4ddaterange_query', function ($, _) {
    return {
        options: {
            ja : {
                autoUpdateInput: false,
                "locale": {
                    format: "YYYY/MM/DD",
                    separator: " - ",
                    applyLabel: '検索',
                    cancelLabel: '取消',
                    fromLabel: '開始',
                    toLabel: '終了',
                    customRangeLabel: "日時指定",
                    weekLabel: "W",
                    daysOfWeek: ["日","月","火","水","木","金","土"],
                    monthNames: ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"],
                    firstDay: 1
                },
                startDate: moment().startOf('day'),
                endDate: moment().startOf('day'),
                showDropdowns: true,
                timePicker: true
            },
            en : {
                autoUpdateInput: false,
                "locale": {
                    format: "MM/DD/YYYY",
                    separator: " - ",
                    applyLabel: "Apply",
                    cancelLabel: "Cancel",
                    fromLabel: "From",
                    toLabel: "To",
                    customRangeLabel: "Custom",
                    weekLabel: "W",
                    daysOfWeek: ["Su","Mo","Tu","We","Th","Fr","Sa"],
                    monthNames: ["January","February","March","April","May","June","July","August","September","October","November","December"],
                    firstDay: 1
                },
                startDate: moment().startOf('day'),
                endDate: moment().startOf('day'),
                showDropdowns: true,
                timePicker: true
            }
        },
        initialize: function() {
            var module = this;
            var lang = this.el.data('lang');

            var form = $(".search-form");
            if ($("#ext_startdate").length === 0) {
                $('<input type="hidden" id="ext_startdate" name="ext_startdate" />').appendTo(form);
            }
            if ($("#ext_enddate").length === 0) {
                $('<input type="hidden" id="ext_enddate" name="ext_enddate" />').appendTo(form);
            }

            var format = 'YYYY-MM-DDTHH:mm:ss';

            var startValue = getURLParameter('ext_startdate');
            var endValue = getURLParameter('ext_enddate');

            var ext_startdate = startValue
                ? moment.utc(startValue, format, true)
                : null;

            var ext_enddate = endValue
                ? moment.utc(endValue, format, true)
                : null;

            // フォーム送信用の値を復元する
            $('#ext_startdate').val(startValue || '');
            $('#ext_enddate').val(endValue || '');

            // 検索条件の表示を復元する
            $('#ext_startdate_after').text(startValue || '');
            $('#ext_enddate_after').text(endValue || '');

            // 言語別の設定を複製する
            var datelocation = $.extend(
                true,
                {},
                lang === 'ja'
                    ? module.options.ja
                    : module.options.en
            );

            // サーバーから渡された、設定タイムゾーンの現在日時
            // この段階ではUTC変換せず、年月日時分秒を保持する
            var now = moment.utc(
                this.el.attr('data-now'),
                moment.ISO_8601,
                true
            );

            datelocation.timePicker24Hour = true;
            datelocation.timePickerSeconds = true;

            // 検索条件があれば復元し、なければ設定TZの当日0時
            datelocation.startDate = (
                ext_startdate && ext_startdate.isValid()
            ) ? ext_startdate.clone() : now.clone().startOf('day');

            datelocation.endDate = (
                ext_enddate && ext_enddate.isValid()
            ) ? ext_enddate.clone() : now.clone().startOf('day');

            $('input[id="daterange"]').daterangepicker(
                datelocation,
            );
            $('input[id="daterange"]').on(
                'apply.daterangepicker',
                function (ev, picker) {
                    if ('ja' === lang) {
                        $(this).val(
                            picker.startDate.format('YYYY/MM/DD')
                            + ' - '
                            + picker.endDate.format('YYYY/MM/DD')
                        );
                    } else {
                        $(this).val(
                            picker.startDate.format('MM/DD/YYYY')
                            + ' - '
                            + picker.endDate.format('MM/DD/YYYY')
                        );
                    }

                    // 設定タイムゾーンの日時として送るため、Zを付けない
                    var start = picker.startDate.format(
                        'YYYY-MM-DDTHH:mm:ss'
                    );
                    var end = picker.endDate.format(
                        'YYYY-MM-DDTHH:mm:ss'
                    );

                    $('#ext_startdate').val(start);
                    $('#ext_enddate').val(end);

                    $('.search-form').submit();
                }
            );
            $('input[id="daterange"]').on('cancel.daterangepicker', function(ev, picker) {
                $(this).val('');
            });

            function getURLParameter(name) {
                return decodeURIComponent((new RegExp('[?|&]' + name + '=' + '([^&;]+?)(&|#|;|$)').exec(location.search)||[,""])[1].replace(/\+/g, '%20'))||null;
            }
        }
    }
});
