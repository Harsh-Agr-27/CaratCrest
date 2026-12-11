(function () {
    var sidebarToggle = document.querySelector("[data-sidebar-toggle]");
    if (sidebarToggle) {
        var collapsedCookie = "caratcrest_sidebar=collapsed";
        var isSidebarCollapsed = document.cookie.split(";").some(function (cookie) {
            return cookie.trim() === collapsedCookie;
        });

        function setSidebarCollapsed(collapsed) {
            document.body.classList.toggle("sidebar-collapsed", collapsed);
            sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
            sidebarToggle.setAttribute("aria-label", collapsed ? "Expand sidebar" : "Collapse sidebar");
            sidebarToggle.setAttribute("title", collapsed ? "Expand sidebar" : "Collapse sidebar");
            sidebarToggle.querySelector("span").textContent = collapsed ? "›" : "‹";
            document.cookie = collapsed
                ? collapsedCookie + "; path=/; max-age=31536000; samesite=lax"
                : "caratcrest_sidebar=; path=/; max-age=0; samesite=lax";
        }

        setSidebarCollapsed(isSidebarCollapsed);
        sidebarToggle.addEventListener("click", function () {
            setSidebarCollapsed(!document.body.classList.contains("sidebar-collapsed"));
        });
    }

    document.querySelectorAll("[data-open-modal]").forEach(function (button) {
        button.addEventListener("click", function () {
            var modal = document.getElementById(button.dataset.openModal);
            if (modal) {
                modal.classList.add("open");
                modal.setAttribute("aria-hidden", "false");
            }
        });
    });

    document.querySelectorAll("[data-close-modal]").forEach(function (button) {
        button.addEventListener("click", function () {
            var modal = button.closest(".modal");
            if (modal) {
                modal.classList.remove("open");
                modal.setAttribute("aria-hidden", "true");
            }
        });
    });

    document.querySelectorAll("[data-confirm-delete]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!window.confirm("Delete this repayment record? This action cannot be undone.")) {
                event.preventDefault();
            }
        });
    });

    var amount = document.getElementById("loanAmount");
    var period = document.getElementById("loanPeriod");
    var mortgageForm = document.querySelector("[data-interest-rate]");
    var monthly = document.getElementById("monthlyInstallment");
    var total = document.getElementById("scheduledTotal");

    function calculate() {
        var principal = parseFloat(amount && amount.value) || 0;
        var rate = parseFloat(mortgageForm && mortgageForm.dataset.interestRate) || 0;
        var months = parseInt(period && period.value) || 0;
        var installment = principal * rate / 100;
        if (monthly) monthly.textContent = "₹" + installment.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        if (total) total.textContent = "₹" + (principal + installment * months).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    [amount, period].forEach(function (input) {
        if (input) input.addEventListener("input", calculate);
    });

    var quickAmount = document.getElementById("quickLoanAmount");
    var quickPeriod = document.getElementById("quickLoanPeriod");
    var quickMonthly = document.getElementById("quickMonthlyInterest");
    var quickTotal = document.getElementById("quickTotalReturn");

    function updateQuickCalculator() {
        var principal = parseFloat(quickAmount && quickAmount.value) || 0;
        var months = parseInt(quickPeriod && quickPeriod.value, 10) || 0;
        var monthlyInterest = principal * 0.03;
        var estimatedTotal = principal + monthlyInterest * months;

        if (quickMonthly) {
            quickMonthly.textContent = "₹" + monthlyInterest.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        }
        if (quickTotal) {
            quickTotal.textContent = "₹" + estimatedTotal.toLocaleString("en-IN", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        }
    }

    [quickAmount, quickPeriod].forEach(function (input) {
        if (input) input.addEventListener("input", updateQuickCalculator);
    });

    var standardCalculator = document.querySelector(".standard-calculator");
    var standardCalcDisplay = document.getElementById("standardCalcDisplay");
    var standardCalcExpression = document.getElementById("standardCalcExpression");

    if (standardCalculator && standardCalcDisplay) {
        var displayValue = "0";
        var storedValue = null;
        var pendingOperator = null;
        var waitingForOperand = false;
        var operatorSymbols = { "+": "+", "-": "−", "*": "×", "/": "÷" };

        function formatCalculatorValue(value) {
            return value.toLocaleString("en-IN", { maximumFractionDigits: 8 });
        }

        function readCalculatorValue() {
            return Number(displayValue.replace(/,/g, ""));
        }

        function updateCalculatorDisplay() {
            standardCalcDisplay.textContent = displayValue;
            if (standardCalcExpression && storedValue !== null && pendingOperator) {
                standardCalcExpression.textContent = formatCalculatorValue(storedValue) + " " + operatorSymbols[pendingOperator];
            }
        }

        function clearCalculator() {
            displayValue = "0";
            storedValue = null;
            pendingOperator = null;
            waitingForOperand = false;
            if (standardCalcExpression) standardCalcExpression.textContent = "";
            updateCalculatorDisplay();
        }

        function calculateResult(left, right, operator) {
            if (operator === "+") return left + right;
            if (operator === "-") return left - right;
            if (operator === "*") return left * right;
            if (operator === "/" && right !== 0) return left / right;
            return null;
        }

        function enterCalculatorDigit(digit) {
            if (waitingForOperand || displayValue === "Error") {
                displayValue = digit;
                waitingForOperand = false;
                if (standardCalcExpression && pendingOperator === null) standardCalcExpression.textContent = "";
            } else {
                displayValue = displayValue === "0" ? digit : displayValue + digit;
            }
            updateCalculatorDisplay();
        }

        function enterCalculatorDecimal() {
            if (waitingForOperand || displayValue === "Error") {
                displayValue = "0.";
                waitingForOperand = false;
                if (standardCalcExpression && pendingOperator === null) standardCalcExpression.textContent = "";
            } else if (displayValue.indexOf(".") === -1) {
                displayValue += ".";
            }
            updateCalculatorDisplay();
        }

        function selectCalculatorOperator(operator) {
            var inputValue = readCalculatorValue();
            if (pendingOperator && !waitingForOperand) {
                var intermediate = calculateResult(storedValue, inputValue, pendingOperator);
                if (intermediate === null || !isFinite(intermediate)) {
                    displayValue = "Error";
                    storedValue = null;
                    pendingOperator = null;
                    waitingForOperand = true;
                    updateCalculatorDisplay();
                    return;
                }
                displayValue = formatCalculatorValue(intermediate);
                storedValue = intermediate;
            } else {
                storedValue = inputValue;
            }
            pendingOperator = operator;
            waitingForOperand = true;
            updateCalculatorDisplay();
        }

        function performCalculatorOperation() {
            if (pendingOperator === null || storedValue === null || waitingForOperand) return;
            var left = storedValue;
            var right = readCalculatorValue();
            var result = calculateResult(left, right, pendingOperator);
            if (result === null || !isFinite(result)) {
                displayValue = "Error";
                if (standardCalcExpression) standardCalcExpression.textContent = "";
            } else {
                displayValue = formatCalculatorValue(result);
                if (standardCalcExpression) {
                    standardCalcExpression.textContent = formatCalculatorValue(left) + " " + operatorSymbols[pendingOperator] + " " + formatCalculatorValue(right) + " =";
                }
            }
            storedValue = null;
            pendingOperator = null;
            waitingForOperand = true;
            updateCalculatorDisplay();
        }

        standardCalculator.addEventListener("click", function (event) {
            var button = event.target.closest("button");
            if (!button) return;

            if (button.dataset.calcDigit !== undefined) {
                enterCalculatorDigit(button.dataset.calcDigit);
            } else if (button.hasAttribute("data-calc-decimal")) {
                enterCalculatorDecimal();
            } else if (button.dataset.calcOperator) {
                selectCalculatorOperator(button.dataset.calcOperator);
            } else if (button.dataset.calcAction === "equals") {
                performCalculatorOperation();
            } else if (button.dataset.calcAction === "clear") {
                clearCalculator();
            } else if (button.dataset.calcAction === "delete") {
                if (!waitingForOperand) {
                    displayValue = displayValue.length > 1 ? displayValue.slice(0, -1) : "0";
                    updateCalculatorDisplay();
                }
            } else if (button.dataset.calcAction === "percent") {
                displayValue = formatCalculatorValue(readCalculatorValue() / 100);
                waitingForOperand = true;
                updateCalculatorDisplay();
            }
        });

        document.addEventListener("keydown", function (event) {
            if (event.target.matches("input, textarea, select")) return;
            if (!standardCalculator.contains(event.target) && event.target !== document.body) return;
            if (/^[0-9]$/.test(event.key)) enterCalculatorDigit(event.key);
            else if (event.key === ".") enterCalculatorDecimal();
            else if (["+", "-", "*", "/"].indexOf(event.key) !== -1) selectCalculatorOperator(event.key);
            else if (event.key === "Enter" || event.key === "=") performCalculatorOperation();
            else if (event.key === "Backspace") {
                event.preventDefault();
                displayValue = displayValue.length > 1 ? displayValue.slice(0, -1) : "0";
                waitingForOperand = false;
                updateCalculatorDisplay();
            } else if (event.key === "Escape") clearCalculator();
        });
    }

    setTimeout(function () {
        document.querySelectorAll(".toast").forEach(function (toast) {
            toast.style.opacity = "0";
            toast.style.transition = "opacity .25s";
            setTimeout(function () { toast.remove(); }, 300);
        });
    }, 3500);
})();
