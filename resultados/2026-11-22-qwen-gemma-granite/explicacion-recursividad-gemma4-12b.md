La **recursividad** es una técnica de programación donde una función se llama a sí misma para resolver un problema. 

La idea fundamental es descomponer un problema complejo en subproblemas más pequeños de la misma naturaleza. Para que una función recursiva no se ejecute infinitamente (causando un error de "stack overflow"), debe tener dos componentes esenciales:

1.  **Caso base:** Es la condición de parada. Es la situación más simple del problema que se puede resolver directamente sin llamar a la función nuevamente.
2.  **Caso recursivo:** Es la parte donde la función se llama a sí misma, pero con un argumento más pequeño o simplificado, acercándose gradualmente hacia el caso base.

---

### ¿Cuándo conviene usarla?

La recursividad es muy potente cuando la estructura del problema es **jerárquica** o **recursiva por naturaleza**.

*   **Estructuras de datos jerárquicas:** Es ideal para recorrer árboles (como el DOM de una página web, sistemas de archivos en disco) o grafos.
*   **Algoritmos de "Divide y Vencerás":** Algoritmos como *Merge Sort* o *Quick Sort* se basan en dividir un problema en dos mitades más pequeñas.
*   **Simplicidad de código:** A veces, una solución recursiva es mucho más limpia y fácil de leer que un bucle complejo (por ejemplo, calcular el factorial o la secuencia de Fibonacci).

### ¿Cuándo NO conviene usarla?

No siempre es la mejor opción. En muchos casos, la recursividad es menos eficiente que la iteración (bucles).

*   **Rendimiento de memoria:** Cada llamada recursiva consume espacio en la "pila de llamadas" (stack). Si la recursividad es muy profunda, puedes agotar la memoria.
*   **Complejidad innecesaria:** Si el problema se puede resolver fácilmente con un bucle `for` o `while`, es preferible usar el bucle porque es más eficiente y evita el riesgo de errores de recursión profunda.
*   **Duplicidad de cálculos:** Algunas funciones recursivas (como la Fibonacci básica) calculan lo mismo muchas veces. En estos casos, se prefiere la **programación dinámica** o una iteración simple.

---

### Ejemplo en Python: Cálculo de Factorial

El factorial de un número $n$ es $n \times (n-1) \times \dots \times 1$.
La lógica es: $factorial(n) = n \times factorial(n-1)$.

```python
def factorial(n):
    # Caso base: El factorial de 1 o 0 es 1
    if n <= 1:
        return 1
    
    # Caso recursivo: n multiplicado por el factorial de n-1
    return n * factorial(n - 1)

# Prueba del código
if __name__ == "__main__":
    numero = 5
    resultado = factorial(numero)
    print(f"El factorial de {numero} es: {resultado}")
```

### Explicación del flujo del ejemplo:
Si llamamos a `factorial(3)`:
1. `factorial(3)` llama a `3 * factorial(2)`.
2. `factorial(2)` llama a `2 * factorial(1)`.
3. `factorial(1)` llega al **caso base** y devuelve `1`.
4. La ejecución "retrocede": `2 * 1` devuelve `2`.
5. Finalmente, `3 * 2` devuelve `6`.