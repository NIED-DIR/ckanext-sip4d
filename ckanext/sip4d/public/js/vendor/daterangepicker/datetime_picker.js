this.ckan.module('sip4d_informationdate_picker', function ($, _) {
    return {
        options: {
            ja : {
                autoUpdateInput: false,
                "locale": {
                    format: "YYYY-MM-DDThh:mm",
                    applyLabel: '設定',
                    cancelLabel: 'クリア',
                    weekLabel: "W",
                    daysOfWeek: ["日","月","火","水","木","金","土"],
                    monthNames: ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"],
                    firstDay: 1
                },
                singleDatePicker: true,
                startDate: moment().startOf('day'),
                endDate: moment().startOf('day'),
                showDropdowns: true,
                timePicker: true
            },
            en : {
                autoUpdateInput: false,
                "locale": {
                    format: "MM/DD/YYYY hh:mm",
                    applyLabel: "Apply",
                    cancelLabel: "Cancel",
                    weekLabel: "W",
                    daysOfWeek: ["Su","Mo","Tu","We","Th","Fr","Sa"],
                    monthNames: ["January","February","March","April","May","June","July","August","September","October","November","December"],
                    firstDay: 1
                },
                singleDatePicker: true,
                startDate: moment().startOf('day'),
                endDate: moment().startOf('day'),
                showDropdowns: true,
                timePicker: true
            }
        },
        initialize: function () {
            var lang = this.el.data('lang');
            var input = $('#field-information_datetime');
            var format = 'YYYY-MM-DDTHH:mm:ss';

            var options = $.extend(
                true,
                {},
                lang === 'ja'
                    ? this.options.ja
                    : this.options.en
            );

            options.locale.format = format;
            options.timePicker24Hour = true;
            options.timePickerSeconds = true;
            options.autoUpdateInput = false;

            /*
             * ここではUTC変換しない。
             * UTCモードを「年月日時分秒の保持」に使い、
             * ブラウザーのタイムゾーン補正を避ける。
             * 実際のUTC変換はPython側で行う。
             */
            var initial = moment.utc(
                input.val() || input.attr('data-now'),
                moment.ISO_8601,
                true
            );

            if (initial.isValid()) {
                options.startDate = initial.clone();
                options.endDate = initial.clone();
            }

            input.daterangepicker(options);

            input.on(
                'apply.daterangepicker',
                function (event, picker) {
                    $(this).val(
                        picker.startDate.format(format)
                    );
                }
            );

            input.on(
                'cancel.daterangepicker',
                function () {
                    $(this).val('');
                }
            );
        }
    }
});
