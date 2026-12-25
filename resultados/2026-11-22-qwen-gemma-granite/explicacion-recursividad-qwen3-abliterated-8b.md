

La **recursividad** en programación es una técnica en la que una función se llama a sí misma para resolver un problema. Esta técnica se basa en dividir un problema complejo en subproblemas más pequeños y similares al original, hasta llegar a un caso base que sea fácil de resolver.

---

### ✅ ¿Cuándo conviene usar la recursividad?

La recursividad es especialmente útil cuando:
1. **El problema se puede dividir en subproblemas idénticos o similares** (por ejemplo, calcular el factorial de un número).
2. **El caso base es claro y fácil de identificar**.
3. **El número de llamadas recursivas es limitado** (para evitar problemas de rendimiento o pila de llamadas).

Ejemplos típicos:
- Cálculo de factoriales.
- Recorrido de árboles o grafos.
- Algoritmos como quicksort o mergesort.

---

### ❌ ¿Cuándo no conviene usar la recursividad?

No conviene usarla cuando:
1. **El problema no se puede dividir fácilmente en subproblemas** (por ejemplo, un bucle lineal simple).
2. **Hay riesgo de **stack overflow** (exceso de llamadas recursivas)**.
3. **La solución iterativa es más eficiente o sencilla**.

---

### 🧾 Ejemplo en Python

#### ✅ Ejemplo de recursividad: Cálculo del factorial

```python
def factorial(n):
    # Caso base: si n es 0 o 1, el factorial es 1
    if n == 0 or n == 1:
        return 1
    else:
        # Llamada recursiva: n * factorial(n-1)
        return n * factorial(n - 1)

# Ejemplo de uso
print(factorial(5))  # Salida: 120
```

---

### 🔍 Explicación del ejemplo

- La función `factorial(n)` calcula el factorial de un número.
- Si `n` es 0 o 1, devuelve 1 (caso base).
- En otro caso, multiplica `n` por el resultado de `factorial(n - 1)`, lo que reduce el problema hasta llegar al caso base.

---

### 📌 Resumen

| Concepto           | Descripción |
|--------------------|-------------|
| **Recursividad**   | Una función que se llama a sí misma. |
| **Cuándo usarla**  | Problemas que se pueden dividir en subproblemas similares. |
| **Cuándo no usarla** | Problemas simples o cuando el riesgo de pila es alto. |

La recursividad es una herramienta poderosa, pero debe usarse con cuidado para evitar errores de rendimiento.